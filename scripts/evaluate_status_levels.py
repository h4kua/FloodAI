#!/usr/bin/env python
"""
Out-of-time evaluation of the city status the site serves (learned decision layer, lag 1) against two baselines,
with a leakage check and calibration fitted on data apart from the test set.

Rows: the city snapshots of scripts/train_decision_layer.py (06/12/18/23 WIB of every DSDA archive day 2016-2021,
the 2025 daily file; label = BPBD flood in any of the 42 model kecamatan that day, large = 5 or more).
Folds: test year Y in (2019, 2020, 2021, 2025). Per fold
  served      the layer as the site trains it: monotone XGBoost on every year < Y, levels at the volume-matched
              thresholds from leave-one-year-out scores of those years (as served), safety rule Siaga 1 -> Bahaya.
  raw         the same model fitted on the years < C only, C = the last year before Y (calibration year).
  calibrated  raw + an isotonic map fitted on year C alone; Y never touches the model, the map or the thresholds.
Baselines
  TMA rules   river posts only: a post at Siaga 3 -> Waspada, Siaga 2 -> Siaga, Siaga 1 -> Bahaya.
  persistence yesterday's BPBD outcome: a flood -> Siaga, 5+ kecamatan -> Bahaya (optimistic: the BPBD record of
              yesterday is rarely complete by the next morning).
Metrics on the test snapshots: per level (Waspada, Siaga, Bahaya, each "at or above") the share of snapshots,
precision, recall and false negatives (flood snapshots below that level), for any flood and for large floods;
ROC-AUC, Brier and ECE (10 equal-width bins) of each probability, with 95 % intervals that resample days; a
reliability diagram before and after calibration.
Leakage check: (1) every fold's training dates end before its test year; (2) the label is not a feature; (3) the
daily model's chance `p` is out of sample per year, but the isotonic map applied to it was fitted on every year's
out-of-sample predictions, test years included; the layer is re-run with the raw `p` to measure what that changes.

Outputs artifacts/reports/status_evaluation.{json,md} and artifacts/reports/figures/status_reliability.png.
Usage (repo root): python scripts/evaluate_status_levels.py [--bootstrap 500] [--cpu] [--rows-cache DIR]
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
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))
from realtime_native import daily_features as dfe  # noqa: E402
from scripts import train_daily_live_model as tdl  # noqa: E402
from scripts import train_decision_layer as tdlayer  # noqa: E402
from utils.paths import REPORTS_DIR  # noqa: E402

LAG = 1
TEST_YEARS = tdlayer.TEST_YEARS
LEVELS = {1: "Waspada", 2: "Siaga", 3: "Bahaya"}
SCORER = "xgb_monotone"
RAIN_CUTOFF = 5.5  # as served (decision_layer.json rain_cutoff_h)


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(np.asarray(p, dtype=float), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def ece(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    idx = np.minimum((p * bins).astype(int), bins - 1)
    return float(sum(abs(y[idx == b].mean() - p[idx == b].mean()) * (idx == b).mean() for b in range(bins) if (idx == b).any()))


def reliability(y: np.ndarray, p: np.ndarray, bins: int = 10) -> list[dict]:
    idx = np.minimum((p * bins).astype(int), bins - 1)
    return [{"bin": f"{b / bins:.1f}-{(b + 1) / bins:.1f}", "n": int((idx == b).sum()),
             "mean_p": round(float(p[idx == b].mean()), 3), "observed": round(float(y[idx == b].mean()), 3)}
            for b in range(bins) if (idx == b).any()]


def level_table(y: np.ndarray, level: np.ndarray) -> dict:
    out = {}
    for k, name in LEVELS.items():
        warn = level >= k
        tp = int((warn & (y == 1)).sum())
        out[name] = {"share": round(float(warn.mean()), 3), "precision": round(tp / max(int(warn.sum()), 1), 3),
                     "recall": round(tp / max(int(y.sum()), 1), 3), "false_negatives": int(((~warn) & (y == 1)).sum())}
    return out


class DayBootstrap:
    """Resamples whole days (a day's four snapshots share one label)."""

    def __init__(self, dates: np.ndarray, n: int, seed: int = 7):
        days, self.inv = np.unique(dates, return_inverse=True)
        rng = np.random.default_rng(seed)
        self.draws = [rng.integers(0, len(days), len(days)) for _ in range(n)]
        self.rows_of = [np.flatnonzero(self.inv == d) for d in range(len(days))]

    def ci(self, stat, *arrays) -> list:
        vals = []
        for draw in self.draws:
            rows = np.concatenate([self.rows_of[d] for d in draw])
            try:
                vals.append(stat(*(a[rows] for a in arrays)))
            except ValueError:
                continue
        point = stat(*arrays)
        return [round(float(point), 3), round(float(np.quantile(vals, 0.025)), 3), round(float(np.quantile(vals, 0.975)), 3)]


def recall_at(k):
    return lambda y, lv: ((lv >= k) & (y == 1)).sum() / max((y == 1).sum(), 1)


def precision_at(k):
    return lambda y, lv: ((lv >= k) & (y == 1)).sum() / max((lv >= k).sum(), 1)


def load_rows(args, raw_p: bool) -> pd.DataFrame:
    """Lag-1 snapshot rows as train_decision_layer builds them; raw_p skips the served isotonic map on `p`."""
    cache = Path(args.rows_cache) / f"rows_lag{LAG}{'_rawp' if raw_p else ''}.pkl" if args.rows_cache else None
    if cache and cache.exists():
        rows = pd.read_pickle(cache)
    else:
        device = "cpu" if args.cpu else "cuda"
        points = tdl.build_points()
        kecamatan = sorted(k for k in points if k in tdl._CANONICAL_BY_SLUG)
        floods = tdl.flood_kecamatan_days()
        floods = floods[(floods["date"] >= tdl.START) & (floods["date"] <= tdl.END)]
        posts = tdl.daily_posts()
        posts = posts.assign(post=posts["post"].map(dfe.post_key))
        city_water = dfe.city_water_by_day(posts)
        bundle = json.loads((tdl.BUNDLE_DIR / "bundle.json").read_text(encoding="utf-8"))
        if raw_p:
            bundle["lags"][str(LAG)]["isotonic"] = {"x": [0.0, 1.0], "y": [0.0, 1.0]}
        inputs = {"points": points, "kecamatan": kecamatan, "floods": floods,
                  "static": tdl.static_table(floods, kecamatan, points),
                  "rain": tdl.daily_rain_by_cell(sorted(set(points.values()))), "city_water": city_water,
                  "bundle": bundle}
        snaps = pd.concat([tdlayer.archive_snapshots(), tdlayer.snapshots_2025(posts)], ignore_index=True)
        p, n_flooded = tdlayer.daily_city_p(LAG, inputs, device)
        rows = tdlayer.assemble(snaps, p, n_flooded, city_water)
        rows["waspada"] = bundle["lags"][str(LAG)]["city_thresholds"]["pre_alert"]
        if cache:
            cache.parent.mkdir(parents=True, exist_ok=True)
            rows.to_pickle(cache)
    rows = rows.dropna(subset=["w_max_d1"]).reset_index(drop=True)
    rows["hour"] = rows["hour"].where(rows["hour"] >= 0, 6)
    bundle = json.loads((tdl.BUNDLE_DIR / "bundle.json").read_text(encoding="utf-8"))
    rows[tdlayer.TODAY] = tdlayer.today_rain(rows, bundle, RAIN_CUTOFF)
    return rows


def run_folds(rows: pd.DataFrame) -> dict[str, np.ndarray]:
    fit, score = tdlayer.make_scorer(SCORER)
    n = len(rows)
    out = {k: np.full(n, np.nan) for k in ("served_p", "raw_p", "cal_p", "platt_p", "iso_oof_p")}
    out["served_level"] = np.full(n, -1)
    out["leak_check"] = []
    current = tdlayer.current_levels(rows, float(rows["waspada"].iloc[0]))
    years = sorted(rows["year"].unique())
    for year in TEST_YEARS:
        test = (rows["year"] == year).to_numpy()
        before = (rows["year"] < year).to_numpy()
        calib_year = max(y for y in years if y < year)
        fit_rows = (rows["year"] < calib_year).to_numpy()
        calib = (rows["year"] == calib_year).to_numpy()
        tr = rows[before].reset_index(drop=True)
        assert rows.loc[before, "date"].max() < rows.loc[test, "date"].min()
        assert rows.loc[calib, "date"].max() < rows.loc[test, "date"].min()
        assert "flood" not in tdlayer.FEATURES and "n_flooded" not in tdlayer.FEATURES
        # served: all earlier years, volume-matched thresholds from leave-one-year-out scores (as the site)
        oof = tdlayer.oof_scores(tr, SCORER)
        thr = tdlayer.volume_matched(oof, current[before])
        model = fit(tr, tr["flood"])
        out["served_p"][test] = score(model, rows[test])
        # served model + a map fitted on the same leave-one-year-out scores the thresholds use (earlier years only).
        # Platt is monotone (ROC-AUC unchanged); isotonic on all earlier years, not one, for comparison.
        platt = LogisticRegression(C=1e6).fit(_logit(oof)[:, None], tr["flood"])
        out["platt_p"][test] = platt.predict_proba(_logit(out["served_p"][test])[:, None])[:, 1]
        iso_oof = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(oof, tr["flood"])
        out["iso_oof_p"][test] = iso_oof.predict(out["served_p"][test])
        out["served_level"][test] = tdlayer.learned_levels(out["served_p"][test], thr, rows.loc[test, "w_max_now"].to_numpy())
        # raw + calibrated: model on years < C, isotonic on year C only
        f = rows[fit_rows].reset_index(drop=True)
        m2 = fit(f, f["flood"])
        out["raw_p"][test] = score(m2, rows[test])
        iso = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(score(m2, rows[calib]), rows.loc[calib, "flood"])
        out["cal_p"][test] = iso.predict(out["raw_p"][test])
        out["leak_check"].append({"test_year": int(year), "train_years": f"{years[0]}-{year - 1 if year != 2025 else 2021}",
                                  "train_last_date": str(rows.loc[before, "date"].max().date()),
                                  "calibration_year": int(calib_year), "model_for_calibration_years": f"{years[0]}-{calib_year - 1}",
                                  "test_first_date": str(rows.loc[test, "date"].min().date()),
                                  "oof_roc_auc": round(float(roc_auc_score(tr["flood"], oof)), 3),
                                  "platt_slope": round(float(platt.coef_[0][0]), 3)})
    return out


def persistence(rows: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    per_day = rows.groupby("date")["n_flooded"].first()
    yday = per_day.reindex(rows["date"] - pd.Timedelta(days=1)).to_numpy()
    yday = np.nan_to_num(yday, nan=0.0)
    level = np.where(yday >= tdlayer.LARGE, 3, np.where(yday >= 1, 2, 0))
    return level, (yday >= 1).astype(float)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--bootstrap", type=int, default=500)
    parser.add_argument("--cpu", action="store_true")
    parser.add_argument("--rows-cache", default="", help="scratch folder for the snapshot rows (pickles this script wrote)")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    warnings.filterwarnings("ignore", category=UserWarning)

    rows = load_rows(args, raw_p=False)
    folds = run_folds(rows)
    test = folds["served_level"] >= 0
    t = rows[test].reset_index(drop=True)
    boot = DayBootstrap(t["date"].to_numpy(), args.bootstrap)
    y = t["flood"].to_numpy()
    y_large = t["large"].to_numpy()
    tma = t["w_max_now"].fillna(0).to_numpy().astype(int)
    pers_level, pers_p = persistence(rows)
    pers_level, pers_p = pers_level[test], pers_p[test]
    served = folds["served_level"][test]
    probs = {"served (as on the site, uncalibrated)": folds["served_p"][test],
             "raw (model without the calibration year)": folds["raw_p"][test],
             "calibrated (isotonic on the calibration year)": folds["cal_p"][test],
             "Platt (on leave-one-year-out scores of earlier years)": folds["platt_p"][test],
             "isotonic (on leave-one-year-out scores of earlier years)": folds["iso_oof_p"][test],
             "persistence (flood yesterday 0/1)": pers_p}
    levels = {"learned layer (served)": served, "TMA rules": tma, "persistence": pers_level}

    report = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "lag": LAG,
              "test_years": list(TEST_YEARS), "test_snapshots": int(len(t)), "test_days": int(t["date"].nunique()),
              "flood_share": round(float(y.mean()), 3), "large_share": round(float(y_large.mean()), 3),
              "leak_check": folds["leak_check"], "levels": {}, "probabilities": {}, "per_year": {}}
    for name, lv in levels.items():
        entry = {"any flood": level_table(y, lv), "large flood": level_table(y_large, lv), "ci": {}}
        for k, lname in LEVELS.items():
            entry["ci"][lname] = {"recall": boot.ci(recall_at(k), y, lv), "precision": boot.ci(precision_at(k), y, lv)}
        report["levels"][name] = entry
    for name, p in probs.items():
        report["probabilities"][name] = {"roc_auc": boot.ci(roc_auc_score, y, p),
                                         "brier": boot.ci(lambda a, b: np.mean((a - b) ** 2), y, p),
                                         "ece": boot.ci(ece, y, p), "reliability": reliability(y, p)}
    for year in TEST_YEARS:
        m = (t["year"] == year).to_numpy()
        report["per_year"][str(year)] = {"snapshots": int(m.sum()), "flood_share": round(float(y[m].mean()), 3),
                                         **{n: level_table(y[m], lv[m]) for n, lv in levels.items()},
                                         "ece": {n: round(ece(y[m], p[m]), 3) for n, p in probs.items() if "persistence" not in n}}

    # Leakage check (3): the layer on the raw daily chance instead of the isotonic one fitted on every year.
    raw_rows = load_rows(args, raw_p=True)
    raw_folds = run_folds(raw_rows)
    rt = raw_folds["served_level"] >= 0
    ry = raw_rows.loc[rt, "flood"].to_numpy()
    report["leak_check_raw_daily_p"] = {
        "note": "same layer with the daily model's chance before the served isotonic map (fitted on every year, test years included)",
        "roc_auc_isotonic_p": boot.ci(roc_auc_score, y, folds["served_p"][test]),
        "roc_auc_raw_p": round(float(roc_auc_score(ry, raw_folds["served_p"][rt])), 3),
        "levels_raw_p": level_table(ry, raw_folds["served_level"][rt])}

    fig_dir = REPORTS_DIR / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    _plot(report, fig_dir / "status_reliability.png")
    (REPORTS_DIR / "status_evaluation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (REPORTS_DIR / "status_evaluation.md").write_text(markdown(report), encoding="utf-8")
    print(markdown(report))
    return 0


def _plot(report: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(5.2, 5.2))
    ax.plot([0, 1], [0, 1], color="#999", lw=1, ls="--", label="perfect")
    for name, colour in [("served (as on the site, uncalibrated)", "#2a6fdb"),
                         ("raw (model without the calibration year)", "#d9822b"),
                         ("calibrated (isotonic on the calibration year)", "#1b9e5a"),
                         ("Platt (on leave-one-year-out scores of earlier years)", "#9b3fb5")]:
        rel = report["probabilities"][name]["reliability"]
        ax.plot([b["mean_p"] for b in rel], [b["observed"] for b in rel], marker="o", color=colour,
                label=f"{name.split(' (')[0]} (ECE {report['probabilities'][name]['ece'][0]})")
    ax.set_xlabel("predicted flood chance")
    ax.set_ylabel("observed flood share")
    ax.set_title(f"City status chance, test {', '.join(map(str, TEST_YEARS))}")
    ax.legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def markdown(r: dict) -> str:
    L = [f"# City status: out-of-time evaluation (lag {r['lag']})", "",
         f"Generated {r['generated_utc']} by `scripts/evaluate_status_levels.py`. Test years {r['test_years']}: "
         f"{r['test_snapshots']} snapshots on {r['test_days']} days; a flood on {r['flood_share']:.1%} of snapshots, "
         f"a large flood (5+ kecamatan) on {r['large_share']:.1%}. Intervals: 95 %, resampling days.", "",
         "## Leakage check", "", "| test year | training data | last training date | calibration year (model fitted on) | first test date |",
         "|---|---|---|---|---|"]
    for f in r["leak_check"]:
        L.append(f"| {f['test_year']} | {f['train_years']} | {f['train_last_date']} | {f['calibration_year']} ({f['model_for_calibration_years']}) | {f['test_first_date']} |")
    lc = r["leak_check_raw_daily_p"]
    L += ["", f"The label is not a feature. The daily model's chance is out of sample per year, but its isotonic map was "
          f"fitted on every year's out-of-sample predictions (test years included). With the raw chance instead: ROC-AUC "
          f"{lc['roc_auc_raw_p']} vs {lc['roc_auc_isotonic_p'][0]} {lc['roc_auc_isotonic_p'][1:]}.", "",
          "## Levels (each level = at or above it)", ""]
    for label in ("any flood", "large flood"):
        L += [f"### {label}", "", "| method | level | share of snapshots | precision | recall | false negatives |", "|---|---|---|---|---|---|"]
        for name, e in r["levels"].items():
            for lname, m in e[label].items():
                ci = e["ci"][lname] if label == "any flood" else None
                prec = f"{m['precision']}" + (f" [{ci['precision'][1]}, {ci['precision'][2]}]" if ci else "")
                rec = f"{m['recall']}" + (f" [{ci['recall'][1]}, {ci['recall'][2]}]" if ci else "")
                L.append(f"| {name} | {lname} | {m['share']} | {prec} | {rec} | {m['false_negatives']} |")
        L.append("")
    L += ["## Probabilities", "", "| probability | ROC-AUC | Brier | ECE |", "|---|---|---|---|"]
    for name, e in r["probabilities"].items():
        L.append(f"| {name} | {e['roc_auc'][0]} [{e['roc_auc'][1]}, {e['roc_auc'][2]}] | {e['brier'][0]} | "
                 f"{e['ece'][0]} [{e['ece'][1]}, {e['ece'][2]}] |")
    L += ["", "The two maps on leave-one-year-out scores use only earlier years (the data the served thresholds use). "
          "Per test year, the ROC-AUC of those scores and the Platt slope: "
          + "; ".join(f"{f['test_year']}: {f['oof_roc_auc']}, slope {f['platt_slope']}" for f in r["leak_check"])
          + ". A negative slope reverses that year's order (2019: its scores come from 2016-2018, patchy water data), "
          "and the observed flood share moves from year to year more than any fixed map can follow.",
          "", "![reliability](figures/status_reliability.png)", "", "## Per test year (any flood)", "",
          "| year | snapshots | flood share | method | Siaga precision | Siaga recall | Bahaya precision | Bahaya recall |",
          "|---|---|---|---|---|---|---|---|"]
    for year, e in r["per_year"].items():
        for name in r["levels"]:
            s, b = e[name]["Siaga"], e[name]["Bahaya"]
            L.append(f"| {year} | {e['snapshots']} | {e['flood_share']} | {name} | {s['precision']} | {s['recall']} | {b['precision']} | {b['recall']} |")
    L += ["", "ECE per year: " + "; ".join(f"{y}: " + ", ".join(f"{n.split(' (')[0]} {v}" for n, v in e["ece"].items())
                                        for y, e in r["per_year"].items()), ""]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
