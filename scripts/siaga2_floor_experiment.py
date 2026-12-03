#!/usr/bin/env python
"""
Siaga-2 floor check (lag 1, nothing changes unless a result holds): should a river post at Siaga 2 raise the
city to at least Tinggi (Siaga), as Siaga 1 already raises it to Sangat tinggi (L1)?

Asked on 3 Dec 2026: Waduk Kaja Ciracas rose 32 -> 99 cm (19:00-20:30 WIB, Siaga 2) and the site stayed at
Sedang, because the learned layer reads only the 14 archive river posts and newer posts act only through the
safety rules.

Archive (test years 2019, 2020, 2021, 2025, each scored by a layer trained on the earlier years, as in
level_rule_experiment.py): served levels vs the same levels raised to Siaga wherever an archive river post is at
Siaga 2+ (w_max_now >= 2). Snapshot and day metrics; paired 95 % intervals resample days.
Live (--start .. today, the 15-minute history rows through the served code, scripts/live_validation.py): the
replayed level vs the same with the floor on EVERY scored post (chronic and gate posts one band lower, as the
city status counts them), and which days it would have changed.

Outputs artifacts/reports/siaga2_floor_experiment.{json,md}.
Usage (repo root): python scripts/siaga2_floor_experiment.py --rows-cache DIR [--start 2026-11-05] [--labels CSV]
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

RANK = {"SAFE": 0, "PRE_ALERT": 1, "WARNING": 2, "DANGER": 3}
NAMES = {0: "Rendah", 1: "Sedang", 2: "Tinggi", 3: "Sangat tinggi"}


def floor(level: np.ndarray, post_rank: np.ndarray) -> np.ndarray:
    """At least Tinggi (2) where a post is at Siaga 2+ (post_rank >= 2)."""
    return np.where(np.nan_to_num(post_rank) >= 2, np.maximum(level, 2), level)


def live_collect(start: pd.Timestamp, labels: str | None) -> tuple[pd.DataFrame, set]:
    import live_validation as lvd
    from realtime_native import daily_model, decision_layer
    from realtime_native.inference import _hydrology, safety_floor

    end = daily_model.wib_date()
    rows = lvd.history(start, end)
    states = lvd.daily_states(list(pd.date_range(start, end, freq="D")), daily_model.city_water_from_rows(rows))
    band = {"siaga1": 3, "siaga2": 2, "siaga3": 1}
    snaps = []
    for r in lvd.with_previous(rows):
        day, posts = daily_model.wib_date(r["fetched_at"]), r.get("poskobanjir")
        st, now = states.get(day), decision_layer.water_now(posts)
        if st is None or now is None or day < start or day > end:
            continue
        out = decision_layer.decide(st, posts, now=r["fetched_at"])
        rules = max(int(now["w_max"] or 0), 1 if st["city_level"] != "SAFE" else 0)
        level = RANK[out["risk_level"]] if out else rules
        if safety_floor(posts) == "DANGER":
            level = 3
        hydro = _hydrology(posts)
        top = max(hydro.stations, key=lambda s: band.get(s.status_siaga_level or s.siaga_level, 0), default=None)
        snaps.append({"day": day, "level": level,
                      "post_rank": band.get(top.status_siaga_level or top.siaga_level, 0) if top else 0,
                      "post": top.station_name if top else None})
    return pd.DataFrame(snaps), lvd.flood_days(labels)


def live_score(frame: pd.DataFrame, floods: set) -> dict:
    served, floored = frame["level"].to_numpy(), floor(frame["level"].to_numpy(), frame["post_rank"].to_numpy())
    per_day = []
    for day, g in frame.assign(floored=floored).groupby("day"):
        a, b = int(g["level"].max()), int(g["floored"].max())
        raised = g[g["floored"] > g["level"]]
        per_day.append({"day": day.date().isoformat(), "served": NAMES[a], "floored": NAMES[b],
                        "snapshots_raised": int(len(raised)), "posts": sorted(set(raised["post"].dropna())),
                        "flood_reported": day in floods})
    return {"snapshots": int(len(frame)),
            "tinggi_plus_share": {"served": round(float((served >= 2).mean()), 3), "floored": round(float((floored >= 2).mean()), 3)},
            "days_changed": [d for d in per_day if d["served"] != d["floored"]],
            "flood_days": [d for d in per_day if d["flood_reported"]]}


def archive(rows: pd.DataFrame, n_boot: int) -> dict:
    from scripts import level_rule_experiment as lre
    from scripts import train_decision_layer as tdl
    from scripts.thesis_experiments import DateBootstrap

    current = tdl.current_levels(rows, float(rows["waspada"].iloc[0]))
    _, level, _ = lre.test_years(rows, current)
    m = level >= 0
    t, served = rows[m], level[m]
    days, w_max = t["date"].to_numpy(), t["w_max_now"].to_numpy()
    floored = floor(served, w_max)
    boot = DateBootstrap(days, n_boot)
    out = {"snapshots": int(m.sum()), "days": int(t["date"].nunique()),
           "raised_snapshots": int((floored != served).sum())}
    for label in ("flood", "large"):
        y = t[label].to_numpy()
        out[label] = {"served": tdl.level_metrics(y, served), "floored": tdl.level_metrics(y, floored),
                      "floored_minus_served": tdl.paired_diffs(boot, y, served, floored)["Siaga"],
                      "days_siaga": {"served": lre.day_metrics(days, y, served, 2), "floored": lre.day_metrics(days, y, floored, 2)}}
    raised = floored != served
    out["raised_flood_share"] = round(float(t["flood"].to_numpy()[raised].mean()), 3) if raised.any() else None
    out["raised_large_share"] = round(float(t["large"].to_numpy()[raised].mean()), 3) if raised.any() else None
    return out


def markdown(r: dict) -> str:
    a, lv = r["archive"], r["live"]
    L = ["# Siaga-2 floor experiment (learned layer, lag 1)", "",
         f"Generated {r['generated_utc']}. Rule tested: a river post at Siaga 2 raises the city to at least Tinggi (Siaga).", "",
         f"## Archive: {a['snapshots']} test snapshots on {a['days']} days (2019-2021, 2025)", "",
         f"Raised snapshots: {a['raised_snapshots']}; a flood that day on {a['raised_flood_share']}, a large flood on "
         f"{a['raised_large_share']}.", "",
         "| label | Siaga+ served: share / recall / precision | with floor | diff recall | diff precision | flood days with Siaga: served -> floor |",
         "|---|---|---|---|---|---|"]
    for label in ("flood", "large"):
        e = a[label]
        s, f, d = e["served"]["Siaga"], e["floored"]["Siaga"], e["floored_minus_served"]
        ds, df = e["days_siaga"]["served"], e["days_siaga"]["floored"]
        L.append(f"| {label} | {s['alarm_share']} / {s['recall']} / {s['precision']} | {f['alarm_share']} / {f['recall']} / "
                 f"{f['precision']} | {d['recall']} | {d['precision']} | recall {ds['day_recall']} -> {df['day_recall']}, "
                 f"precision {ds['day_precision']} -> {df['day_precision']} |")
    L += ["", f"## Live {r['live_period'][0]}..{r['live_period'][1]} ({lv['snapshots']} snapshots, every post)", "",
          f"Share of snapshots at Tinggi or higher: {lv['tinggi_plus_share']['served']} -> {lv['tinggi_plus_share']['floored']}.", "",
          "| day | replayed | with floor | snapshots raised | posts | flood reported |", "|---|---|---|---|---|---|"]
    for d in lv["days_changed"]:
        L.append(f"| {d['day']} | {d['served']} | {d['floored']} | {d['snapshots_raised']} | {', '.join(d['posts'])} | "
                 f"{'yes' if d['flood_reported'] else 'no'} |")
    L += ["", "Flood days reported: " + (", ".join(f"{d['day']} ({d['served']} -> {d['floored']})" for d in lv["flood_days"]) or "none")]
    return "\n".join(L) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--rows-cache", required=True)
    parser.add_argument("--start", default="2026-11-05")
    parser.add_argument("--labels", default="")
    parser.add_argument("--bootstrap", type=int, default=1000)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    warnings.filterwarnings("ignore", category=UserWarning)
    from dotenv import load_dotenv

    load_dotenv(_PROJECT_ROOT / ".env")
    sys.path.insert(0, str(_PROJECT_ROOT / "scripts"))
    start = pd.Timestamp(args.start)
    frame, floods = live_collect(start, args.labels or None)  # before the archive part (level_rule_experiment.py)
    from scripts import train_decision_layer as tdl

    layer = json.loads(tdl.OUT.read_text(encoding="utf-8"))
    bundle = json.loads((tdl.tdl.BUNDLE_DIR / "bundle.json").read_text(encoding="utf-8"))
    rows = tdl.build_rows(argparse.Namespace(rows_cache=args.rows_cache), "cuda")[1]
    rows = rows.dropna(subset=["w_max_d1"]).reset_index(drop=True)
    rows["hour"] = rows["hour"].where(rows["hour"] >= 0, 6)
    rows[tdl.TODAY] = tdl.today_rain(rows, bundle, layer.get("rain_cutoff_h", 5.0))
    report = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "live_period": [start.date().isoformat(), frame["day"].max().date().isoformat()],
              "archive": archive(rows, args.bootstrap), "live": live_score(frame, floods)}
    from utils.paths import REPORTS_DIR

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "siaga2_floor_experiment.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    (REPORTS_DIR / "siaga2_floor_experiment.md").write_text(markdown(report), encoding="utf-8")
    print(markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
