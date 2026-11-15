"""Fit the F2 reliability layer (validation only) and compute F6 subgroup intervals (test, reporting only).

Run from the repo root:  python -m scripts.build_reliability
Outputs: models/reliability_v1.json, reports/results/06_reliability.json, reports/results/07_subgroup_intervals.json
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import config as C  # noqa: E402
from src.data import load_raw  # noqa: E402
from src.fairness import group_metrics_ci  # noqa: E402
from src.reliability import (LEVELS, agreement_band, conformal_set, fit_conformal_levels,  # noqa: E402
                             review_flag, save_artifact)
from src.split import get_frames  # noqa: E402


def main():
    bundle = joblib.load(C.MODEL_DIR / "churn_bundle.joblib")
    pipe, ch, thr = bundle["pipeline"], bundle["challengers"], bundle["meta"]["threshold"]
    F = get_frames(load_raw())
    val, test = F["batch1_validation"], F["batch2_test"]

    # ---- fit on validation only
    bv = agreement_band(pipe, ch, val[C.RAW_FEATURES])
    q = fit_conformal_levels(val.Exited, bv.p, val.Geography)
    wide = float(np.quantile(bv.band_width, 0.90))           # top 10% widest bands on validation

    # ---- validate the review flag on validation (rule: flagged cases must be less accurate)
    sets90 = [conformal_set(p, g, q, 0.90) for p, g in zip(bv.p, val.Geography)]
    flag = np.array([review_flag(s, w, wide) for s, w in zip(sets90, bv.band_width)])
    err = ((bv.p >= thr).astype(int) != val.Exited).values
    flag_check = {"flagged_share": float(flag.mean()), "error_rate_flagged": float(err[flag].mean()),
                  "error_rate_not_flagged": float(err[~flag].mean())}

    # ---- one-time reporting on the sealed test set (no choices made from these)
    bt = agreement_band(pipe, ch, test[C.RAW_FEATURES])
    coverage = {}
    for lv in LEVELS:
        s = [conformal_set(p, g, q, lv) for p, g in zip(bt.p, test.Geography)]
        hit = [(y == 1 and x in ("churn", "uncertain")) or (y == 0 and x in ("stay", "uncertain")) for y, x in zip(test.Exited, s)]
        coverage[f"{lv:.2f}"] = {"coverage": float(np.mean(hit)), "uncertain_share": float(np.mean([x == "uncertain" for x in s]))}
    save_artifact(q, wide, {"validation_flag_check": flag_check})

    test_age = pd.cut(test.Age, [17, 30, 40, 50, 60, 100], labels=["18-30", "31-40", "41-50", "51-60", "61+"]).astype(str)
    sub = pd.concat([group_metrics_ci(test.Exited, bt.p, test[c] if c != "AgeBand" else test_age, thr).assign(attribute=c)
                     for c in ["Gender", "Geography", "AgeBand"]])
    out = C.RESULTS_DIR
    (out / "06_reliability.json").write_text(json.dumps({
        "fitted_on": "batch1_validation", "levels": list(LEVELS), "wide_band_threshold": wide,
        "validation_flag_check": flag_check, "test_coverage_reporting_only": coverage,
        "validation_band_width_quantiles": bv.band_width.quantile([.5, .9, .99]).round(4).to_dict()}, indent=2, default=float))
    (out / "07_subgroup_intervals.json").write_text(json.dumps({"partition": "batch2_test (reporting only)", "threshold": thr,
        "rows": sub.to_dict("records")}, indent=2, default=float))
    print(json.dumps({"wide_band": round(wide, 4), "flag_check": flag_check, "coverage": coverage}, indent=1))


if __name__ == "__main__":
    main()
