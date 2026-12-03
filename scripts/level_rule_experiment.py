#!/usr/bin/env python
"""
Level-rule checks for the learned decision layer (lag 1, nothing changes unless a result holds):

1. Cap: the layer's own Sangat tinggi (Bahaya) only when a river post is at Siaga 2 or higher; otherwise
   it shows Tinggi (Siaga). The Siaga-1 safety rule still gives Bahaya.
2. Sedang (Waspada) threshold: fewer Waspada snapshots (share of the training years' snapshots x 0.85 /
   0.70 / 0.55) against how many flood days still get at least one Waspada.
3. Newer posts: how often each DSDA post outside the 14 archive river posts sits at Siaga 3+ / 2+ / 1 in
   the live history (a post that is high most of the time would fire the safety rules without a flood).

Test (1, 2): years 2019, 2020, 2021, 2025, each scored by a layer trained on the earlier years with its
volume-matched thresholds, as served. Snapshot metrics as in train_decision_layer.py plus day metrics
(a day is warned when any of its snapshots is); paired 95 % intervals resample days. Live (1, 2, 3): the
15-minute history rows from --start replayed through the served layer (scripts/live_validation.py).

Outputs artifacts/reports/level_rule_experiment.{json,md}.
Usage (repo root): python scripts/level_rule_experiment.py --rows-cache DIR [--start 2026-11-05] [--labels CSV]
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from scripts import train_decision_layer as tdl  # noqa: E402
from scripts.thesis_experiments import DateBootstrap  # noqa: E402
from utils.paths import REPORTS_DIR  # noqa: E402

LAG = 1
SEDANG_SHARES = (1.0, 0.85, 0.70, 0.55)


def cap(level: np.ndarray, w_max_now: np.ndarray, min_post: int = 2) -> np.ndarray:
    """Bahaya from the layer only with a post at Siaga 2+ (w_max >= 2); Siaga 1 (3) stays Bahaya."""
    out = level.copy()
    out[(out == 3) & (np.nan_to_num(w_max_now) < min_post)] = 2
    return out


def day_metrics(days: np.ndarray, y: np.ndarray, level: np.ndarray, k: int) -> dict:
    frame = pd.DataFrame({"d": days, "y": y, "w": level >= k}).groupby("d").agg(y=("y", "max"), w=("w", "max"))
    tp = int((frame["y"] & frame["w"]).sum())
    return {"flood_days": int(frame["y"].sum()), "warned_days": int(frame["w"].sum()),
            "day_recall": round(tp / max(int(frame["y"].sum()), 1), 3),
            "day_precision": round(tp / max(int(frame["w"].sum()), 1), 3)}


def test_years(rows: pd.DataFrame, current: np.ndarray):
    """Per test year: scores, the served levels, and the Waspada thresholds at each share."""
    fit, score_fn = tdl.make_scorer("xgb_monotone")
    score = np.full(len(rows), np.nan)
    level = np.full(len(rows), -1)
    wasp = {s: np.full(len(rows), np.nan) for s in SEDANG_SHARES}
    for year in tdl.TEST_YEARS:
        train, test = (rows["year"] < year).to_numpy(), (rows["year"] == year).to_numpy()
        tr = rows[train].reset_index(drop=True)
        oof = tdl.oof_scores(tr, "xgb_monotone")
        thr = tdl.volume_matched(oof, current[train])
        score[test] = score_fn(fit(tr, tr["flood"]), rows[test])
        level[test] = tdl.learned_levels(score[test], thr, rows.loc[test, "w_max_now"].to_numpy())
        base = float((current[train] >= 1).mean())
        for s in SEDANG_SHARES:
            wasp[s][test] = min(float(np.quantile(oof, 1 - base * s)), thr[2])
    return score, level, wasp


def with_sedang(level: np.ndarray, score: np.ndarray, t: np.ndarray) -> np.ndarray:
    out = level.copy()
    out[(out == 1) & (score < t)] = 0
    return out


def archive(rows: pd.DataFrame, n_boot: int) -> dict:
    current = tdl.current_levels(rows, float(rows["waspada"].iloc[0]))
    score, level, wasp = test_years(rows, current)
    m = level >= 0
    t, sc, lv_ = rows[m], score[m], level[m]
    days, w_max = t["date"].to_numpy(), t["w_max_now"].to_numpy()
    boot = DateBootstrap(days, n_boot)
    out = {"snapshots": int(m.sum()), "days": int(t["date"].nunique()), "cap": {}, "sedang": {}}
    capped = cap(lv_, w_max)
    for label in ("flood", "large"):
        y = t[label].to_numpy()
        out["cap"][label] = {"served": tdl.level_metrics(y, lv_), "capped": tdl.level_metrics(y, capped),
                             "capped_minus_served": tdl.paired_diffs(boot, y, lv_, capped),
                             "days_bahaya": {"served": day_metrics(days, y, lv_, 3), "capped": day_metrics(days, y, capped, 3)}}
    layer_only = (lv_ == 3) & (np.nan_to_num(w_max) < 2)
    out["cap"]["layer_only_bahaya"] = {"snapshots": int(layer_only.sum()),
                                       "flood_share": round(float(t["flood"].to_numpy()[layer_only].mean()), 3) if layer_only.any() else None,
                                       "large_share": round(float(t["large"].to_numpy()[layer_only].mean()), 3) if layer_only.any() else None}
    y = t["flood"].to_numpy()
    served = with_sedang(lv_, sc, wasp[1.0][m])
    for s in SEDANG_SHARES:
        alt = with_sedang(lv_, sc, wasp[s][m])
        out["sedang"][str(s)] = {"threshold_mean": round(float(np.nanmean(wasp[s][m])), 4),
                                 "snapshots": tdl.level_metrics(y, alt)["Waspada"],
                                 "days": day_metrics(days, y, alt, 1),
                                 "days_large": day_metrics(days, t["large"].to_numpy(), alt, 1),
                                 "minus_served": tdl.paired_diffs(boot, y, served, alt)["Waspada"]}
    return out


def live(start: pd.Timestamp, labels: str | None, archive_sedang: dict | None = None, collected=None) -> dict:
    """collected = live_collect(...) when the replay ran earlier (it must run before the archive part,
    which loads the training modules and changes what the replay sees: 2194 vs 2659 snapshots)."""
    frame, floods, posts_seen, start, end = collected or live_collect(start, labels)
    return live_score(frame, floods, posts_seen, start, end, archive_sedang)


def live_collect(start: pd.Timestamp, labels: str | None):
    import live_validation as lvd
    from realtime_native import daily_model, decision_layer, daily_features as dfe
    from services.snapshot_refresh import drop_stale_posts

    end = daily_model.wib_date()
    rows = lvd.history(start, end)
    states = lvd.daily_states(list(pd.date_range(start, end, freq="D")), daily_model.city_water_from_rows(rows))
    floods = lvd.flood_days(labels)
    snaps, posts_seen = [], defaultdict(lambda: [0, 0, 0, 0])
    for r in rows:
        day, posts = daily_model.wib_date(r["fetched_at"]), r.get("poskobanjir") or []  # all posts, stale ones too
        for p in posts:
            key, s = dfe.post_key(p.get("nama_pintu_air")), dfe.status_level(p.get("status_siaga"))
            if key in dfe.RIVER_POSTS or np.isnan(s):
                continue
            c = posts_seen[p.get("nama_pintu_air")]
            c[0] += 1
            c[1] += int(s >= 1)
            c[2] += int(s >= 2)
            c[3] += int(s >= 3)
        fresh = drop_stale_posts(r).get("poskobanjir")  # what the served code reads
        st, now = states.get(day), decision_layer.water_now(fresh)
        if st is None or now is None:
            continue
        out = decision_layer.decide(st, fresh, now=r["fetched_at"])
        if out is None:
            continue
        snaps.append({"day": day, "score": out["score"], "level": out["risk_level"], "w_max": now["w_max"] or 0,
                      "thr": out["thresholds"]})
    return pd.DataFrame(snaps), floods, posts_seen, start, end


def live_score(frame, floods, posts_seen, start, end, archive_sedang) -> dict:
    rank = {"SAFE": 0, "PRE_ALERT": 1, "WARNING": 2, "DANGER": 3}
    lvl = frame["level"].map(rank).to_numpy()
    lvl = np.where(frame["w_max"].to_numpy() >= 3, 3, lvl)
    thr = json.loads(tdl.OUT.read_text(encoding="utf-8"))["lags"]["1"]["thresholds"]
    res = {"period": [start.date().isoformat(), end.date().isoformat()], "snapshots": int(len(frame)),
           "flood_days": sorted(d.date().isoformat() for d in floods if start <= d <= end), "thresholds": thr}
    capped = cap(lvl, frame["w_max"].to_numpy())
    res["cap"] = {"bahaya_snapshots_served": int((lvl == 3).sum()), "bahaya_snapshots_capped": int((capped == 3).sum()),
                  "bahaya_days_served": sorted({d.date().isoformat() for d, v in zip(frame["day"], lvl) if v == 3}),
                  "bahaya_days_capped": sorted({d.date().isoformat() for d, v in zip(frame["day"], capped) if v == 3})}
    res["sedang"] = {}
    for s, e in archive_sedang.items():
        # The live threshold for a share = the served Waspada threshold moved by the archive's ratio.
        ratio = e["threshold_mean"] / archive_sedang["1.0"]["threshold_mean"]
        t = frame["thr"].map(lambda x: x["PRE_ALERT"]).to_numpy() * ratio  # each snapshot's own lag
        alt = with_sedang(lvl, frame["score"].to_numpy(), t)
        warned = {pd.Timestamp(d) for d, v in zip(frame["day"], alt) if v >= 1}
        res["sedang"][s] = {"threshold_lag1": round(float(thr["PRE_ALERT"]) * ratio, 4),
                            "snapshot_share": round(float((alt >= 1).mean()), 3),
                            "warned_days": len(warned), "warned_flood_days": len(warned & {pd.Timestamp(d) for d in floods})}
    res["newer_posts"] = {name: {"readings": c[0], "siaga3_plus": round(c[1] / c[0], 3), "siaga2_plus": round(c[2] / c[0], 3),
                                 "siaga1": round(c[3] / c[0], 3)}
                          for name, c in sorted(posts_seen.items(), key=lambda kv: -kv[1][1] / kv[1][0]) if c[0]}
    return res


def markdown(r: dict) -> str:
    a, lv = r["archive"], r["live"]
    L = ["# Level-rule experiment (learned layer, lag 1)", "",
         f"Generated {r['generated_utc']}. Archive test: {a['snapshots']} snapshots on {a['days']} days (2019-2021, 2025).",
         "", "## 1. Sangat tinggi only with a post at Siaga 2+", ""]
    o = a["cap"]["layer_only_bahaya"]
    L.append(f"Layer-only Bahaya (no post at Siaga 2+): {o['snapshots']} test snapshots, flood that day {o['flood_share']}, "
             f"large flood {o['large_share']}.")
    for label in ("flood", "large"):
        c = a["cap"][label]
        L += ["", f"**{label}**: Bahaya snapshots served {c['served']['Bahaya']} -> capped {c['capped']['Bahaya']}; "
              f"difference {c['capped_minus_served']['Bahaya']}. Siaga served {c['served']['Siaga']} -> capped {c['capped']['Siaga']}. "
              f"Days with Bahaya: served {c['days_bahaya']['served']} -> capped {c['days_bahaya']['capped']}."]
    L += ["", f"Live {lv['period'][0]}..{lv['period'][1]} ({lv['snapshots']} snapshots): Bahaya snapshots "
          f"{lv['cap']['bahaya_snapshots_served']} -> {lv['cap']['bahaya_snapshots_capped']}; days "
          f"{lv['cap']['bahaya_days_served']} -> {lv['cap']['bahaya_days_capped']}.",
          "", "## 2. Fewer Sedang", "",
          "| Waspada share x | threshold (mean) | snapshots: share / recall / precision | flood days warned | large days warned | non-flood days warned | diff recall / precision | live share | live days (flood) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for s, e in a["sedang"].items():
        d, dl, live_e, sn = e["days"], e["days_large"], lv["sedang"][s], e["snapshots"]
        L.append(f"| {s} | {e['threshold_mean']} | {sn['alarm_share']} / {sn['recall']} / {sn['precision']} | "
                 f"{d['day_recall']} | {dl['day_recall']} | {d['warned_days'] - round(d['day_recall'] * d['flood_days'])} | "
                 f"{e['minus_served']['recall']} / {e['minus_served']['precision']} | {live_e['snapshot_share']} | "
                 f"{live_e['warned_days']} ({live_e['warned_flood_days']}) |")
    L += ["", "## 3. Newer posts in the live history (share of readings)", "",
          "| post | readings | Siaga 3+ | Siaga 2+ | Siaga 1 |", "|---|---|---|---|---|"]
    for name, e in lv["newer_posts"].items():
        L.append(f"| {name} | {e['readings']} | {e['siaga3_plus']} | {e['siaga2_plus']} | {e['siaga1']} |")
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
    collected = live_collect(pd.Timestamp(args.start), args.labels or None)
    layer = json.loads(tdl.OUT.read_text(encoding="utf-8"))
    bundle = json.loads((tdl.tdl.BUNDLE_DIR / "bundle.json").read_text(encoding="utf-8"))
    rows = tdl.build_rows(argparse.Namespace(rows_cache=args.rows_cache), "cuda")[LAG]
    rows = rows.dropna(subset=["w_max_d1"]).reset_index(drop=True)
    rows["hour"] = rows["hour"].where(rows["hour"] >= 0, 6)
    rows[tdl.TODAY] = tdl.today_rain(rows, bundle, layer.get("rain_cutoff_h", 5.0))
    report = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "lag": LAG,
              "rain_cutoff_h": layer.get("rain_cutoff_h", 5.0)}
    report["archive"] = archive(rows, args.bootstrap)
    report["live"] = live(pd.Timestamp(args.start), args.labels or None, report["archive"]["sedang"], collected)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "level_rule_experiment.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    (REPORTS_DIR / "level_rule_experiment.md").write_text(markdown(report), encoding="utf-8")
    print(markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
