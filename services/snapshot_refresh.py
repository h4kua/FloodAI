"""
Fresh realtime-snapshot builder.

Reuses the canonical poskobanjir ingestion pipeline (poskobanjir/main.py) to build
a snapshot with the EXACT same shape as the bundled realtime_snapshot.json, then
hands it to the Supabase snapshot repository.

Why a subprocess instead of an in-process import: poskobanjir/ is a self-contained
sub-project whose modules use bare imports (``from config import …``,
``from services.fetcher import …``) that assume poskobanjir/ is the sys.path root.
Those top-level names collide with the FastAPI app's own ``config``/``services``
packages, so it cannot be imported here. Running it as a subprocess (cwd=poskobanjir/)
respects its import root and reuses the builder verbatim — guaranteeing format parity
with zero duplicated fetch/parse logic.

build_fresh_snapshot() never raises: on any failure it returns an empty-but-shaped
snapshot stamped with the current UTC time.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from utils.paths import DEFAULT_REALTIME_SNAPSHOT, PROJECT_ROOT

logger = logging.getLogger("flood.snapshot_refresh")

_POSKOBANJIR_DIR = PROJECT_ROOT / "poskobanjir"
_POSKOBANJIR_ENTRY = "main.py"

# Internal build budget. The /internal/refresh-snapshot endpoint applies its own
# (larger) overall timeout; this caps just the subprocess so a hung upstream fetch
# cannot block indefinitely.
# 120s allows for sequential BMKG alert-detail fetches from Railway (US→Indonesia
# latency means 14 alerts × ~4s each ≈ 56s, well within the old 40s budget).
_BUILD_TIMEOUT_S = 120.0

_SNAPSHOT_KEYS = (
    "fetched_at_utc",
    "location",
    "openweather",
    "poskobanjir",
    "bmkg_alerts",
    "bmkg_feed",
    "summary",
    "source_attribution",
)


def _empty_snapshot() -> dict:
    """An empty-but-correctly-shaped snapshot stamped with the current UTC time."""
    return {
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        "location": "",
        "openweather": {},
        "poskobanjir": [],
        "bmkg_alerts": [],
        "bmkg_feed": [],
        "summary": {},
        "source_attribution": {},
    }


# Readings no rule, layer, map or Riwayat should read; they leave the snapshot for "poskobanjir_set_aside",
# each with a "set_aside" reason. The layer counts a missing post as normal, as in training.
# - stale: DSDA keeps serving a post's last reading after the post stops reporting. Rumah Jaga Kali Asin (Muara
#   Angke) kept its 15 Nov 17:35 reading (294.6 cm, Siaga 2) until 22 Nov; P.A. Karet 1 and Kaliduri send
#   "0001-01-01" with 0 cm. 5 Nov-3 Dec 2026: 3.8 % of readings were > 3 h behind the snapshot's newest, 238 at Siaga 3+.
# - feed_stale: every post > 3 h behind the snapshot's own time (the whole feed stalled); the site then runs as in a
#   DSDA outage (no posts, the rules and the daily model decide).
# - implausible: above twice the post's Siaga 1 limit, or more than 300 cm from DSDA's own previous reading.
#   Bendung Katulampa 2 read 0 -> 540 cm (Siaga 1 200) -> 1.4 cm on 12 Nov 2026 and set the city to Bahaya; the
#   highest real reading of 5 Nov-3 Dec was Jembatan Kali Krukut at 1.36x its Siaga 1 (the 1 Dec flood). The
#   300 cm jump rule is poskobanjir/processing/cleaner.py's, which only ever filtered the CSV, not the snapshot.
_STALE_AFTER = timedelta(hours=3)
_MAX_SIAGA1_MULTIPLE = 2.0
_MAX_JUMP_CM = 300.0


def _reading_time(record: dict) -> datetime | None:
    text = str(record.get("tanggal") or "").strip()
    if not text:
        return None
    try:
        ts = datetime.fromisoformat(text)
    except ValueError:
        return None
    if ts.year < 2000:
        return datetime.min.replace(tzinfo=timezone.utc)  # the feed's "no reading" placeholder
    return ts if ts.tzinfo else ts.replace(tzinfo=timezone(timedelta(hours=7)))  # naive = WIB


def _num(value) -> float | None:
    try:
        return float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _implausible(record: dict) -> bool:
    level, siaga1, before = _num(record.get("tinggi_air")), _num(record.get("siaga1")), _num(record.get("tinggi_air_sebelumnya"))
    if level is None:
        return record.get("tinggi_air") not in (None, "")  # a reading that is not a number
    if siaga1 and siaga1 > 0 and level > _MAX_SIAGA1_MULTIPLE * siaga1:
        return True
    return before is not None and abs(level - before) > _MAX_JUMP_CM


def drop_bad_posts(snapshot: dict) -> dict:
    """Move stale and implausible post readings to poskobanjir_set_aside (see above).
    A post without a readable time is judged on its value only."""
    posts = snapshot.get("poskobanjir")
    if not isinstance(posts, list) or not posts:
        return snapshot
    times = [_reading_time(p) if isinstance(p, dict) else None for p in posts]
    real = [t for t in times if t is not None and t.year >= 2000]
    newest = max(real) if real else None
    fetched = _reading_time({"tanggal": str(snapshot.get("fetched_at_utc") or snapshot.get("fetched_at") or "")})
    feed_stale = newest is not None and fetched is not None and fetched.year >= 2000 and fetched - newest > _STALE_AFTER
    kept, aside = [], []
    for post, t in zip(posts, times):
        if not isinstance(post, dict):
            continue
        reason = ("feed_stale" if feed_stale and t is not None else
                  "stale" if t is not None and newest is not None and newest - t > _STALE_AFTER else
                  "implausible" if _implausible(post) else None)
        (aside.append({**post, "set_aside": reason}) if reason else kept.append(post))
    return {**snapshot, "poskobanjir": kept, "poskobanjir_set_aside": aside}


# Posts set aside in the previous built snapshot: when one comes back, DSDA's "previous reading" is the one from
# before the gap, so its rise is not a 15-minute rise and must not feed the rapid-rise rule (L1.6).
_last_set_aside: set[str] = set()


def _forget_gap_rises(snapshot: dict) -> dict:
    global _last_set_aside
    for post in snapshot.get("poskobanjir") or []:
        if str(post.get("nama_pintu_air")) in _last_set_aside:
            post.pop("tinggi_air_sebelumnya", None)
    _last_set_aside = {str(p.get("nama_pintu_air")) for p in snapshot.get("poskobanjir_set_aside") or []}
    return snapshot


def summarize_sources(snapshot: dict) -> dict:
    """
    Derive per-source success from snapshot content. Returns
    ``{"ok": [...], "failed": [...]}`` over {"openweather","poskobanjir","bmkg"}.
    Logs each failed source at WARNING.
    """
    ow = snapshot.get("openweather")
    pos = snapshot.get("poskobanjir")
    feed = snapshot.get("bmkg_feed")
    alerts = snapshot.get("bmkg_alerts")

    status = {
        "openweather": isinstance(ow, dict) and bool(ow),
        "poskobanjir": isinstance(pos, list) and bool(pos),
        "bmkg": bool(feed) or bool(alerts),
    }
    ok = [name for name, good in status.items() if good]
    failed = [name for name, good in status.items() if not good]
    for name in failed:
        logger.warning("snapshot_source_failed source=%s", name)
    return {"ok": ok, "failed": failed}


def _mtime(path) -> float:
    try:
        return os.path.getmtime(path)
    except OSError:
        return 0.0


async def build_fresh_snapshot() -> dict:
    """
    Build a fresh snapshot by running the poskobanjir pipeline as a subprocess and
    reading the file it writes. Never raises.

    Returns the freshly built snapshot dict, or an empty-but-shaped snapshot (with a
    current ``fetched_at_utc``) when the build fails or does not produce a new file
    (e.g. the upstream poskobanjir source returned nothing, which makes the canonical
    pipeline abort before writing).
    """
    mtime_before = _mtime(DEFAULT_REALTIME_SNAPSHOT)

    try:
        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            _POSKOBANJIR_ENTRY,
            cwd=str(_POSKOBANJIR_DIR),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=os.environ.copy(),
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=_BUILD_TIMEOUT_S)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            logger.warning("snapshot_build_timeout timeout_s=%s", _BUILD_TIMEOUT_S)
            return _empty_snapshot()

        if proc.returncode != 0:
            tail = (stderr or b"").decode("utf-8", "replace")[-500:]
            logger.warning(
                "snapshot_build_nonzero_exit code=%s stderr_tail=%s", proc.returncode, tail
            )
            # fall through: the file may still be stale; mtime check below decides.
    except Exception as exc:  # noqa: BLE001 — builder must never raise.
        logger.warning("snapshot_build_subprocess_failed error_type=%s error=%s", type(exc).__name__, exc)
        return _empty_snapshot()

    # The canonical pipeline aborts (without writing) when all data sources fail.
    # If the file's mtime did not advance, fall back to the last Supabase snapshot
    # rather than returning an empty snapshot — this keeps the API responsive during
    # transient outages (TMA offline, OpenWeather rate-limit, etc.).
    if _mtime(DEFAULT_REALTIME_SNAPSHOT) <= mtime_before:
        logger.warning("snapshot_build_no_fresh_file path=%s — trying Supabase fallback", str(DEFAULT_REALTIME_SNAPSHOT))
        try:
            from db.snapshot_repository import _load_latest_snapshot_sync
            cached = _load_latest_snapshot_sync()
            if cached and isinstance(cached, dict) and cached.get("fetched_at_utc"):
                logger.info("snapshot_build_using_supabase_fallback fetched_at=%s", cached.get("fetched_at_utc"))
                return cached
        except Exception as _fb_exc:
            logger.warning("snapshot_build_supabase_fallback_failed error=%s", _fb_exc)
        return _empty_snapshot()

    try:
        with open(DEFAULT_REALTIME_SNAPSHOT, encoding="utf-8") as fh:
            snapshot = json.load(fh)
    except (OSError, ValueError) as exc:
        logger.warning("snapshot_build_read_failed error_type=%s error=%s", type(exc).__name__, exc)
        return _empty_snapshot()

    if not isinstance(snapshot, dict) or not snapshot.get("fetched_at_utc"):
        logger.warning("snapshot_build_invalid_shape")
        return _empty_snapshot()

    # Guarantee every expected key is present (shape parity), without overwriting
    # values the canonical builder produced.
    empty = _empty_snapshot()
    for key in _SNAPSHOT_KEYS:
        snapshot.setdefault(key, empty[key])
    snapshot = _forget_gap_rises(drop_bad_posts(snapshot))
    if snapshot.get("poskobanjir_set_aside"):  # logged here only: history readers call drop_bad_posts per row
        logger.info("snapshot_posts_set_aside n=%s posts=%s", len(snapshot["poskobanjir_set_aside"]),
                    [(str(p.get("nama_pintu_air")), p["set_aside"]) for p in snapshot["poskobanjir_set_aside"]][:10])
    _write_back(snapshot)
    return snapshot


def _write_back(snapshot: dict, path=None) -> None:
    """The live prediction, chat and crew analysis read the snapshot FILE, not Supabase: give them the filtered one."""
    path = Path(path or DEFAULT_REALTIME_SNAPSHOT)
    tmp = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps(snapshot, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)
    except (OSError, TypeError, ValueError) as exc:
        logger.warning("snapshot_write_back_failed error_type=%s error=%s", type(exc).__name__, exc)


def _fetched_at(snapshot) -> datetime | None:
    try:
        return datetime.fromisoformat(str(snapshot.get("fetched_at_utc")).replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        return None


async def restore_latest(path=None) -> bool:
    """At startup, before the first refresh: Supabase's last saved snapshot (id 'latest') replaces an older or
    missing local file, so a restart never serves an old snapshot (the image once shipped a 29 Oct file and the
    site showed it until the first refresh). Returns True when it wrote the file. Never raises."""
    path = Path(path or DEFAULT_REALTIME_SNAPSHOT)
    try:
        from db.snapshot_repository import load_latest_snapshot

        saved = await load_latest_snapshot()
    except Exception as exc:  # noqa: BLE001
        logger.warning("snapshot_restore_failed error_type=%s error=%s", type(exc).__name__, exc)
        return False
    saved_at = _fetched_at(saved) if isinstance(saved, dict) else None
    if saved_at is None:
        return False
    try:
        local_at = _fetched_at(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        local_at = None
    if local_at is not None and local_at >= saved_at:
        return False
    _write_back(saved, path)
    logger.info("snapshot_restored fetched_at=%s", saved.get("fetched_at_utc"))
    return True
