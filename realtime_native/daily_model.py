"""
The daily kecamatan flood model on the live site (bundle in models/daily_bundle/, trained and tested
by scripts/train_daily_live_model.py; report artifacts/reports/daily_live_model.md).

For today's WIB date D it gives each of the 42 kecamatan a calibrated probability that BPBD records
a flood there today, from IMERG Early rain through D-L (L = 1, 2 or 3: the most recent complete WIB
day). Giovanni serves Early about 28 h late, so the newest hours come straight from the GES DISC files
(~4.5 h late): D-1 is complete from about 05:00 WIB, and lag 2 serves only when the files fail. The city's river-post Siaga status on D-1
and D-2 (our own 15-minute history rows in Supabase), the kecamatan's flood history and the season.
The city probability is the highest kecamatan probability; the lag's Waspada threshold (8 model days
a month; the model never sets Siaga or Bahaya) turns it into a level for the decision engine's L3, where the water-level, BMKG
and data-quality rules still apply.

Heavy work (Giovanni, Supabase) runs only in refresh(), called by the API scheduler, never in a
visitor's request. The result lives in memory for its WIB date; current() returns it or None, and
callers then keep the monthly realtime-native model. Nothing is read from or written to disk, so
tests and replays of past snapshots are unaffected. DAILY_MODEL_ENABLED=false switches it off.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from realtime_native import daily_features as dfe
from realtime_native.imerg_client import ImergUnavailable, fetch_rate, fetch_recent
from services.snapshot_refresh import drop_bad_posts

logger = logging.getLogger("flood.daily_model")

BUNDLE_DIR = Path(__file__).resolve().parents[1] / "models" / "daily_bundle"
RAIN_DAYS = 35            # the API's 0.85 daily decay leaves < 1 % after 30 days
RAIN_TTL = timedelta(minutes=25)  # new Early files every 30 min; refresh() runs every 30 min
FILE_DAYS = 3             # never read more than this many days of files (Giovanni covers the rest)
GAP_DAYS = 11             # holes in Giovanni's series this far back are filled from the files (lag 3 + 7-day sum)
WIB = timezone(timedelta(hours=7))
LEVELS = (("danger", "DANGER"), ("warning", "WARNING"), ("pre_alert", "PRE_ALERT"))

_lock = threading.Lock()
_state: dict | None = None
_rain_cache: dict = {}    # {"fetched": datetime, "start": Timestamp, "daily": {...}, "strict": {...}}
_water_cache: dict = {}   # {date: city water features of that WIB day (dict) or None}
_file_cache: dict = {}    # {half-hour (UTC): {cell: rate}} read from GES DISC files
# The last refresh's outcome, for /readyz: it failed silently for two days on 29-30 Nov 2026.
last_refresh: dict = {"at": None, "ok": None, "reason": None}
_hole_misses: dict = {}   # {half-hour (UTC): when a hole fill found no file}; retried after HOLE_RETRY
HOLE_RETRY = timedelta(hours=6)
_post_cache: dict = {}    # {date: {river post key: highest status that WIB day}} (the wilayah layer reads D-1)


class DailyModelUnavailable(RuntimeError):
    pass


def enabled() -> bool:
    return os.getenv("DAILY_MODEL_ENABLED", "true").strip().lower() == "true"


@lru_cache(maxsize=1)
def load_bundle() -> dict:
    from xgboost import Booster

    bundle = json.loads((BUNDLE_DIR / "bundle.json").read_text(encoding="utf-8"))
    for lag, spec in bundle["lags"].items():
        booster = Booster()
        booster.load_model(str(BUNDLE_DIR / spec["model_file"]))
        spec["booster"] = booster
    return bundle


def wib_date(now=None) -> pd.Timestamp:
    """WIB calendar date of ``now`` (datetime or ISO string; naive means UTC)."""
    ts = pd.Timestamp(now) if now is not None else pd.Timestamp.now(tz="UTC")
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    return pd.Timestamp(ts.tz_convert("Asia/Jakarta").date())


# ---------------------------------------------------------------- inputs

def _rain(cells: list[str], today: pd.Timestamp, now: datetime) -> tuple[dict, dict, dict]:
    """Daily WIB rain per cell for the last RAIN_DAYS days (counted when >= 44 half-hours), the days
    with all 48 half-hours, and today's half-hours so far ({cell: {WIB start "HH:MM": mm}}, for the
    learned decision layer). Cached for RAIN_TTL."""
    start = today - pd.Timedelta(days=RAIN_DAYS)
    cached = _rain_cache
    if cached and cached["start"] == start and now - cached["fetched"] < RAIN_TTL:
        return cached["daily"], cached["strict"], cached["today"]
    start_utc = start - pd.Timedelta(hours=7)  # WIB midnight
    end_utc = pd.Timestamp(now.astimezone(timezone.utc).replace(tzinfo=None))

    def one(cell):
        return cell, fetch_rate(cell, start_utc, end_utc)

    with ThreadPoolExecutor(max_workers=4) as pool:
        rates = dict(pool.map(one, cells))
    rates = _with_recent_files(rates, cells, pd.Timestamp(start_utc, tz="UTC"), pd.Timestamp(end_utc, tz="UTC"))
    daily = {c: dfe.wib_daily_rain(r) for c, r in rates.items()}
    strict = {c: _strict_days(r) for c, r in rates.items()}
    today_mm = {c: today_halfhours(r, today) for c, r in rates.items()}
    _rain_cache.clear()
    _rain_cache.update(fetched=now, start=start, daily=daily, strict=strict, today=today_mm)
    return daily, strict, today_mm


def today_halfhours(rate: pd.Series, today: pd.Timestamp) -> dict[str, float]:
    """{WIB start "HH:MM": mm} of the half-hours of WIB day ``today`` present in ``rate`` (mm/h, UTC)."""
    rate = rate.dropna()
    idx = rate.index.tz_convert(None) if rate.index.tz is not None else rate.index
    local = idx + pd.Timedelta(hours=7)
    keep = local.normalize() == today
    return {f"{t:%H:%M}": round(float(v) * 0.5, 4) for t, v in zip(local[keep], rate.to_numpy()[keep])}


def _with_recent_files(rates: dict, cells: list[str], start_utc: pd.Timestamp, end_utc: pd.Timestamp) -> dict:
    """Fill the hours after Giovanni's last value (common to every cell) from the GES DISC files.
    Giovanni's values win where both exist; a file failure keeps Giovanni alone (lag 2)."""
    lasts = [r.dropna().index.max() for r in rates.values() if r.notna().any()]
    after = min(lasts) + pd.Timedelta(minutes=30) if len(lasts) == len(rates) else start_utc
    after = max(after, end_utc - pd.Timedelta(days=FILE_DAYS))
    for old in [ts for ts in _file_cache if ts < start_utc]:
        del _file_cache[old]
    try:
        recent = fetch_recent(cells, after, end_utc, cache=_file_cache)
    except ImergUnavailable as exc:
        logger.warning("daily_model recent IMERG files unavailable: %s", exc)
        return rates
    rates = {c: rates[c].combine_first(recent[c]) if not recent[c].empty else rates[c] for c in cells}
    # Giovanni's own series has holes now and then (14 half-hours on 24-27 Nov 2026), and one hole of
    # more than four half-hours voids that WIB day, so every lag's 7-day window failed and the site fell
    # back to the monthly model for two days. Read just those half-hours from the files.
    gap_start = max(start_utc, end_utc - pd.Timedelta(days=GAP_DAYS))
    grid = pd.date_range(gap_start.ceil("30min"), after, freq="30min", inclusive="left")
    holes = set()
    for r in rates.values():
        have = r.dropna().index
        have = have.tz_localize("UTC") if have.tz is None else have.tz_convert("UTC")
        holes |= set(grid.difference(have))
    # A half-hour GES DISC does not serve either is not asked for again until HOLE_RETRY has passed (each try lists
    # that day's directory while the heavy-job lock is held).
    now = datetime.now(timezone.utc)
    for ts in [ts for ts, at in _hole_misses.items() if now - at >= HOLE_RETRY or ts < gap_start]:
        del _hole_misses[ts]
    holes -= set(_hole_misses)
    if not holes:
        return rates
    filled: dict[str, list[pd.Series]] = {c: [] for c in cells}
    asked: set = set()   # holes on days GES DISC answered; only these can be marked as not served
    # One call per UTC day that has holes, so only those days' directories are listed.
    for day in sorted({ts.floor("D") for ts in holes}):
        wanted = {ts for ts in holes if ts.floor("D") == day}
        try:
            got = fetch_recent(cells, min(wanted), max(wanted) + pd.Timedelta(minutes=30), cache=_file_cache, only=wanted)
        except ImergUnavailable as exc:
            # A failed request (e.g. ConnectionError) says nothing about the files: retry on the next refresh,
            # not after HOLE_RETRY (2 Dec 2026: one network error kept every hole blocked for 6 h).
            logger.warning("daily_model IMERG hole fill unavailable: %s", exc)
            break
        asked |= wanted
        for c in cells:
            filled[c].append(got[c])
    found = {ts for parts in filled.values() for part in parts for ts in part.dropna().index}
    for ts in asked - found:
        _hole_misses[ts] = now
    logger.info("daily_model IMERG holes: %d filled from the files, %d not served, %d not asked",
                len(holes & found), len(asked - found), len(holes - asked))
    out = {}
    for c in cells:
        parts = [p for p in filled[c] if not p.empty]
        out[c] = _utc(rates[c]).combine_first(pd.concat(parts)) if parts else rates[c]
    return out


def _utc(series: pd.Series) -> pd.Series:
    idx = series.index
    return series.set_axis(idx.tz_localize("UTC") if idx.tz is None else idx.tz_convert("UTC"))


def _strict_days(rate: pd.Series) -> pd.Series:
    idx = rate.index
    local = idx.tz_convert(None) + dfe.WIB if idx.tz is not None else idx + dfe.WIB
    present = pd.Series(rate.notna().to_numpy(), index=local).groupby(local.floor("D")).sum()
    return present >= 48


def posts_from_rows(rows: list[dict]) -> pd.DataFrame:
    """History rows ({fetched_at, poskobanjir}) -> (post key, WIB date, status) per reading."""
    records = []
    for row in rows:
        ts = pd.Timestamp(row.get("fetched_at"))
        if ts.tzinfo is None:
            ts = ts.tz_localize("UTC")
        day = pd.Timestamp(ts.tz_convert("Asia/Jakarta").date())
        for post in drop_bad_posts(row).get("poskobanjir") or []:  # as the live snapshot does
            if isinstance(post, dict):
                records.append((dfe.post_key(post.get("nama_pintu_air")), day, dfe.status_level(post.get("status_siaga"))))
    return pd.DataFrame(records, columns=["post", "date", "status"])


def city_water_from_rows(rows: list[dict]) -> pd.DataFrame:
    """History rows ({fetched_at, poskobanjir}) -> city water features per WIB day."""
    posts = posts_from_rows(rows)
    if posts.empty:
        return pd.DataFrame(columns=dfe.WATER_DAY)
    return dfe.city_water_by_day(posts)


def _history_rows(start_utc: datetime, end_utc: datetime) -> list[dict]:
    from db.supabase_client import get_supabase_client

    client = get_supabase_client()
    rows, offset = [], 0
    while True:
        res = (client.table("realtime_snapshot_store")
               .select("fetched_at,poskobanjir:snapshot->poskobanjir")
               .like("id", "history:%")
               .gte("fetched_at", start_utc.isoformat()).lt("fetched_at", end_utc.isoformat())
               .order("fetched_at").range(offset, offset + 499).execute())
        batch = res.data or []
        rows += batch
        if len(batch) < 500:
            return rows
        offset += 500


def _water(today: pd.Timestamp) -> pd.DataFrame:
    """City water features of D-1 and D-2 from our history rows; completed days are cached."""
    days = [today - pd.Timedelta(days=k) for k in (1, 2)]
    missing = [d for d in days if d not in _water_cache]
    if missing:
        start = (min(missing) - pd.Timedelta(hours=7)).to_pydatetime().replace(tzinfo=timezone.utc)
        end = (max(missing) + pd.Timedelta(hours=17)).to_pydatetime().replace(tzinfo=timezone.utc)
        try:
            posts = posts_from_rows(_history_rows(start, end))
            city = dfe.city_water_by_day(posts) if not posts.empty else pd.DataFrame(columns=dfe.WATER_DAY)
        except Exception as exc:  # noqa: BLE001 - water is optional; the model takes NaN
            logger.warning("daily_model water history unavailable: %s", type(exc).__name__)
            posts = city = None
        for d in missing:
            if city is not None:
                _water_cache[d] = city.loc[d].to_dict() if d in city.index else None
                river = posts[(posts["date"] == d) & posts["post"].isin(dfe.RIVER_POSTS)].dropna(subset=["status"])
                _post_cache[d] = {k: float(v) for k, v in river.groupby("post")["status"].max().items()}
        for cache in (_water_cache, _post_cache):
            for old in [d for d in cache if d < today - pd.Timedelta(days=7)]:
                del cache[old]
    known = {d: _water_cache[d] for d in days if _water_cache.get(d)}
    return pd.DataFrame.from_dict(known, orient="index", columns=dfe.WATER_DAY) if known else pd.DataFrame(columns=dfe.WATER_DAY)


# ---------------------------------------------------------------- model

def choose_lag(daily: dict, strict: dict, today: pd.Timestamp) -> int:
    """Smallest lag whose day is complete in every cell (all 48 half-hours) with the six days
    before it counted too (the 7-day sum needs them)."""
    for lag in dfe.LAGS:
        day = today - pd.Timedelta(days=lag)
        window = pd.date_range(day - pd.Timedelta(days=6), day, freq="D")
        if all(bool(strict[c].get(day, False)) and daily[c].reindex(window).notna().all() for c in daily):
            return lag
    raise DailyModelUnavailable("IMERG Early has no complete day in the last three")


def predict(daily: dict, strict: dict, water_city: pd.DataFrame, today: pd.Timestamp, bundle: dict | None = None) -> dict:
    bundle = bundle or load_bundle()
    lag = choose_lag(daily, strict, today)
    spec = bundle["lags"][str(lag)]
    index = pd.date_range(today - pd.Timedelta(days=RAIN_DAYS), today, freq="D")
    up = bundle["upstream_cells"]
    bogor, depok = daily[up["bogor"]].reindex(index), daily[up["depok"]].reindex(index)
    water = dfe.water_features(water_city, [today]).iloc[0]
    season = dfe.season([today]).iloc[0]
    rows, names = [], []
    for slug, k in bundle["kecamatan"].items():
        rain = dfe.rain_features(daily[k["cell"]].reindex(index), bogor, depok, lag).loc[today]
        rows.append({**rain.to_dict(), "hist_rate": k["hist_rate"], **season.to_dict(),
                     "elevation": k["elevation"], "slope": k["slope"], **water.to_dict()})
        names.append(slug)
    from xgboost import DMatrix

    X = pd.DataFrame(rows, columns=bundle["features"])
    raw = spec["booster"].predict(DMatrix(X))
    iso = spec["isotonic"]
    prob = np.clip(np.interp(raw, iso["x"], iso["y"]), 0.0, 1.0)
    thr = spec["city_thresholds"]
    kecamatan = {slug: {"name": bundle["kecamatan"][slug]["name"], "probability": round(float(p), 4),
                        "risk_level": level_for(float(p), thr)} for slug, p in zip(names, prob)}
    top = max(kecamatan, key=lambda s: kecamatan[s]["probability"])
    city_p = kecamatan[top]["probability"]
    rain_day = today - pd.Timedelta(days=lag)
    return {
        "model_version": bundle["version"],
        "date": today.date().isoformat(),
        "lag_days": lag,
        "rain_through": rain_day.date().isoformat(),
        "rain_7d_mm_city_max": round(float(X["rain_7"].max()), 1),
        "upstream_bogor_mm": round(float(bogor.get(rain_day, np.nan)), 1),
        "water_days": [d.date().isoformat() for d in (today - pd.Timedelta(days=1), today - pd.Timedelta(days=2))
                       if d in water_city.index],
        "city_probability": city_p,
        "city_level": level_for(city_p, thr),
        "top_kecamatan": kecamatan[top]["name"],
        "thresholds": {"pre_alert": thr["pre_alert"], "warning": thr["warning"], "danger": thr["danger"]},
        "kecamatan": kecamatan,
        # Yesterday's river posts (the learned decision layer reads them); None where unknown.
        "water_d1": {c: (None if pd.isna(water[f"{c}_d1"]) else float(water[f"{c}_d1"])) for c in dfe.WATER_DAY},
    }


def level_for(p: float, thr: dict) -> str:
    for key, level in LEVELS:
        if p >= thr[key]:
            return level
    return "SAFE"


# ---------------------------------------------------------------- state

def refresh(now: datetime | None = None) -> dict | None:
    """Recompute today's predictions (scheduler only). Never raises; keeps the last good state."""
    global _state
    if not enabled():
        return None
    now = now or datetime.now(timezone.utc)
    with _lock:
        try:
            bundle = load_bundle()
            today = wib_date(now)
            cells = sorted({k["cell"] for k in bundle["kecamatan"].values()} | set(bundle["upstream_cells"].values()))
            daily, strict, today_mm = _rain(cells, today, now)
            state = predict(daily, strict, _water(today), today, bundle)
            state["today_halfhours"] = today_mm
            state["posts_d1"] = _post_cache.get(today - pd.Timedelta(days=1))
            state["computed_at_utc"] = now.astimezone(timezone.utc).isoformat(timespec="seconds")
            _state = state
            _save_state(state)
            last_refresh.update(at=now.isoformat(timespec="seconds"), ok=True, reason=None)
            logger.info("daily_model_refreshed date=%s lag=%s city_p=%.4f level=%s",
                        state["date"], state["lag_days"], state["city_probability"], state["city_level"])
            return state
        except (ImergUnavailable, DailyModelUnavailable) as exc:
            last_refresh.update(at=now.isoformat(timespec="seconds"), ok=False, reason=str(exc)[:160])
            logger.warning("daily_model_unavailable reason=%s", exc)
        except Exception as exc:  # noqa: BLE001 - the site falls back to the monthly model
            last_refresh.update(at=now.isoformat(timespec="seconds"), ok=False, reason=type(exc).__name__)
            logger.error("daily_model_failed error_type=%s error=%s", type(exc).__name__, exc)
        return None


def current(now: datetime | None = None) -> dict | None:
    """Today's predictions, or None (disabled, not computed yet, or computed for another date)."""
    state = _state
    if not enabled() or state is None or state["date"] != wib_date(now).date().isoformat():
        return None
    return state


def day_changed(now: datetime | None = None) -> bool:
    """True after WIB midnight while the state still holds an earlier day, until refresh() runs.
    current() serves nothing then, so the status fell back to the monthly model (Tinggi at 00:07
    WIB on 4 and 5 Dec 2026)."""
    state = _state
    return enabled() and state is not None and state["date"] != wib_date(now).date().isoformat()


# Today's state also lives in one Supabase row, so a restart does not hand the first visitors the
# monthly model while refresh() runs cold (~20-30 s; Tinggi on 3 Dec 2026 13:16 UTC).
STATE_ROW_ID = "daily_state"


def _save_state(state: dict) -> None:
    try:
        from db.supabase_client import get_supabase_client

        row = json.loads(json.dumps(state), parse_constant=lambda _: None)  # NaN is not valid jsonb
        get_supabase_client().table("realtime_snapshot_store").upsert(
            {"id": STATE_ROW_ID, "snapshot": row, "fetched_at": state["computed_at_utc"]}).execute()
    except Exception as exc:  # noqa: BLE001 - the in-memory state still serves
        logger.warning("daily_state_save_failed error_type=%s error=%s", type(exc).__name__, exc)


def restore(now: datetime | None = None) -> dict | None:
    """At startup: today's last saved state, until the first refresh() replaces it. Never raises."""
    global _state
    if not enabled() or _state is not None:
        return _state
    try:
        from db.supabase_client import get_supabase_client

        res = (get_supabase_client().table("realtime_snapshot_store").select("snapshot")
               .eq("id", STATE_ROW_ID).limit(1).execute())
        state = (res.data or [{}])[0].get("snapshot")
    except Exception as exc:  # noqa: BLE001
        logger.warning("daily_state_restore_failed error_type=%s error=%s", type(exc).__name__, exc)
        return None
    if not isinstance(state, dict) or state.get("date") != wib_date(now).date().isoformat():
        return None
    with _lock:
        if _state is None:
            _state = state
            logger.info("daily_state_restored date=%s computed_at=%s", state["date"], state.get("computed_at_utc"))
    return _state


def _reset_for_tests() -> None:
    global _state
    _state = None
    _rain_cache.clear()
    _water_cache.clear()
    _file_cache.clear()
    _post_cache.clear()


def rain_summary(days: int = 14) -> dict | None:
    """Satellite rain of the last ``days`` complete WIB days (Jakarta mean and wettest model cell,
    Bogor upstream) and today's rain so far, from the cached IMERG Early fetch; None before the
    first refresh."""
    cached = _rain_cache
    if not cached:
        return None
    bundle = load_bundle()
    kec_cells = sorted({k["cell"] for k in bundle["kecamatan"].values()})
    bogor = bundle["upstream_cells"]["bogor"]
    daily = cached["daily"]
    frame = pd.DataFrame({c: daily[c] for c in kec_cells if c in daily}).sort_index()
    frame = frame.dropna(how="all").tail(days)

    def mm(value):
        return None if value is None or pd.isna(value) else round(float(value), 1)

    out = [{"date": d.date().isoformat(), "jakarta_mean": mm(row.mean()), "jakarta_max": mm(row.max()),
            "bogor": mm(daily[bogor].get(d)) if bogor in daily else None}
           for d, row in frame.iterrows()]
    today = cached.get("today") or {}
    sums = {c: sum((today.get(c) or {}).values()) for c in kec_cells}
    starts = sorted({s for c in kec_cells for s in (today.get(c) or {})})
    return {"days": out,
            "today": {"jakarta_mean": mm(sum(sums.values()) / len(sums)) if sums else None,
                      "jakarta_max": mm(max(sums.values())) if sums else None,
                      "bogor": mm(sum((today.get(bogor) or {}).values())),
                      "through": starts[-1] if starts else None}}
