"""Evaluation metrics, calibration diagnostics, lift and bootstrap confidence intervals."""
import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss,
                             f1_score, log_loss, precision_score, recall_score, roc_auc_score)


def precision_at_k(y, p, frac=0.1):
    y, p = np.asarray(y), np.asarray(p)
    k = max(1, int(round(len(y) * frac)))
    top = np.argsort(-p, kind="stable")[:k]
    return y[top].mean()


def lift_at_k(y, p, frac=0.1):
    return precision_at_k(y, p, frac) / np.mean(y)


def expected_calibration_error(y, p, n_bins=10):
    """Equal-frequency ECE: average |observed rate - mean predicted| weighted by bin size."""
    y, p = np.asarray(y), np.asarray(p)
    bins = pd.qcut(p, q=n_bins, duplicates="drop", labels=False)
    df = pd.DataFrame({"y": y, "p": p, "b": bins})
    g = df.groupby("b").agg(obs=("y", "mean"), pred=("p", "mean"), n=("y", "size"))
    return float((g["n"] * (g["obs"] - g["pred"]).abs()).sum() / len(df))


def calibration_table(y, p, n_bins=10):
    y, p = np.asarray(y), np.asarray(p)
    bins = pd.qcut(p, q=n_bins, duplicates="drop")
    return (pd.DataFrame({"y": y, "p": p, "bin": bins})
            .groupby("bin", observed=True)
            .agg(mean_predicted=("p", "mean"), observed_rate=("y", "mean"), n=("y", "size"))
            .reset_index(drop=True))


def classification_metrics(y, p, threshold=0.5):
    y, p = np.asarray(y), np.asarray(p)
    yhat = (p >= threshold).astype(int)
    return {
        "roc_auc": roc_auc_score(y, p),
        "pr_auc": average_precision_score(y, p),
        "brier": brier_score_loss(y, p),
        "log_loss": log_loss(y, np.clip(p, 1e-6, 1 - 1e-6)),
        "ece": expected_calibration_error(y, p),
        "accuracy": accuracy_score(y, yhat),
        "precision": precision_score(y, yhat, zero_division=0),
        "recall": recall_score(y, yhat, zero_division=0),
        "f1": f1_score(y, yhat, zero_division=0),
        "precision_at_10pct": precision_at_k(y, p, 0.10),
        "lift_at_10pct": lift_at_k(y, p, 0.10),
        "flag_rate": yhat.mean(),
        "threshold": threshold,
    }


def bootstrap_ci(y, p, metric_fn, n_boot=1000, seed=42, alpha=0.05):
    """Percentile bootstrap CI for any metric(y, p)."""
    rng = np.random.default_rng(seed)
    y, p = np.asarray(y), np.asarray(p)
    stats = []
    n = len(y)
    for _ in range(n_boot):
        ix = rng.integers(0, n, n)
        if y[ix].min() == y[ix].max():
            continue
        stats.append(metric_fn(y[ix], p[ix]))
    lo, hi = np.percentile(stats, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return float(metric_fn(y, p)), float(lo), float(hi)


def paired_bootstrap_diff(y, p_a, p_b, metric_fn=roc_auc_score, n_boot=1000, seed=42):
    """CI of metric(a) - metric(b) on the same resamples; if it spans 0 the models are not
    distinguishable on this sample."""
    rng = np.random.default_rng(seed)
    y, p_a, p_b = map(np.asarray, (y, p_a, p_b))
    diffs = []
    for _ in range(n_boot):
        ix = rng.integers(0, len(y), len(y))
        if y[ix].min() == y[ix].max():
            continue
        diffs.append(metric_fn(y[ix], p_a[ix]) - metric_fn(y[ix], p_b[ix]))
    return float(np.mean(diffs)), *map(float, np.percentile(diffs, [2.5, 97.5]))


def gain_table(y, p, n_bins=10):
    """Decile gains: share of all churners captured when contacting the top x%."""
    y, p = np.asarray(y), np.asarray(p)
    order = np.argsort(-p, kind="stable")
    ys = y[order]
    rows = []
    for d in range(1, n_bins + 1):
        k = int(round(len(y) * d / n_bins))
        rows.append({"top_pct": d * 100 // n_bins, "customers": k,
                     "churners_captured": int(ys[:k].sum()),
                     "pct_of_all_churners": ys[:k].sum() / y.sum(),
                     "precision": ys[:k].mean(), "lift": ys[:k].mean() / y.mean()})
    return pd.DataFrame(rows)


def best_f1_threshold(y, p):
    grid = np.linspace(0.05, 0.95, 181)
    scores = [f1_score(y, (p >= t).astype(int), zero_division=0) for t in grid]
    i = int(np.argmax(scores))
    return float(grid[i]), float(scores[i])


def threshold_for_precision(y, p, min_precision=0.6):
    """Lowest threshold whose precision >= target (maximises recall under a precision floor)."""
    grid = np.linspace(0.05, 0.95, 181)
    for t in grid:
        yhat = (p >= t).astype(int)
        if yhat.sum() > 0 and precision_score(y, yhat) >= min_precision:
            return float(t)
    return float(grid[-1])
