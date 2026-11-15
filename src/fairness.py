"""Subgroup performance audit (error-rate parity and calibration by group)."""
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from .evaluate import expected_calibration_error


def group_metrics(y, p, groups, threshold):
    y, p, groups = np.asarray(y), np.asarray(p), np.asarray(groups)
    rows = []
    for g in np.unique(groups):
        m = groups == g
        yy, pp = y[m], p[m]
        yhat = (pp >= threshold).astype(int)
        tp = ((yhat == 1) & (yy == 1)).sum()
        fp = ((yhat == 1) & (yy == 0)).sum()
        fn = ((yhat == 0) & (yy == 1)).sum()
        tn = ((yhat == 0) & (yy == 0)).sum()
        rows.append({
            "group": g, "n": int(m.sum()), "churn_rate": yy.mean(),
            "mean_predicted": pp.mean(), "flag_rate": yhat.mean(),
            "tpr_recall": tp / (tp + fn) if tp + fn else np.nan,
            "fpr": fp / (fp + tn) if fp + tn else np.nan,
            "precision": tp / (tp + fp) if tp + fp else np.nan,
            "roc_auc": roc_auc_score(yy, pp) if len(np.unique(yy)) > 1 else np.nan,
            "ece": expected_calibration_error(yy, pp, n_bins=5),
        })
    out = pd.DataFrame(rows)
    return out


def group_metrics_ci(y, p, groups, threshold, n_boot=1000, seed=42, min_n_warning=150):
    """F6: subgroup recall / false-alarm rate / precision / churn rate with 95% bootstrap CIs.
    Reporting only: computed on frozen predictions, never used to change the model."""
    y, p, groups = np.asarray(y), np.asarray(p), np.asarray(groups)
    rng = np.random.default_rng(seed)
    rows = []
    for g in np.unique(groups):
        m = groups == g
        yy, yh = y[m], (p[m] >= threshold).astype(int)
        def stats(yv, hv):
            tp = ((hv == 1) & (yv == 1)).sum(); fp = ((hv == 1) & (yv == 0)).sum()
            fn = ((hv == 0) & (yv == 1)).sum(); tn = ((hv == 0) & (yv == 0)).sum()
            return {"recall": tp / (tp + fn) if tp + fn else np.nan, "false_alarm_rate": fp / (fp + tn) if fp + tn else np.nan,
                    "precision": tp / (tp + fp) if tp + fp else np.nan, "churn_rate": yv.mean()}
        point = stats(yy, yh)
        boots = []
        for _ in range(n_boot):
            ix = rng.integers(0, len(yy), len(yy))
            boots.append(stats(yy[ix], yh[ix]))
        b = pd.DataFrame(boots)
        for k, v in point.items():
            lo, hi = np.nanpercentile(b[k], [2.5, 97.5])
            rows.append({"group": str(g), "n": int(m.sum()), "metric": k, "value": float(v), "ci_low": float(lo),
                         "ci_high": float(hi), "small_group": bool(m.sum() < min_n_warning)})
    return pd.DataFrame(rows)


def disparity_summary(table: pd.DataFrame):
    """Max-min gaps (equalized-odds style) and min/max ratio of flag rates."""
    return {
        "tpr_gap": float(table["tpr_recall"].max() - table["tpr_recall"].min()),
        "fpr_gap": float(table["fpr"].max() - table["fpr"].min()),
        "flag_rate_ratio": float(table["flag_rate"].min() / table["flag_rate"].max()),
        "calibration_gap": float((table["mean_predicted"] - table["churn_rate"]).abs().max()),
    }
