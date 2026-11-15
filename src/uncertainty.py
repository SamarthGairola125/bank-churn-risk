"""Reliability of individual predictions: split conformal prediction and model disagreement.

Split conformal (binary): nonconformity score s = 1 - p(true class) on a calibration set.
For a new customer the prediction set contains every label whose score is <= the
(1 - alpha) quantile q. If the set is {0, 1} the model cannot make a confident call at that
confidence level -> route to human review. Guarantee: coverage >= 1 - alpha on average,
assuming calibration and new data are exchangeable (same distribution).

Mondrian variant: compute q separately per group (e.g. Geography) so that coverage holds
within each group, not only on average.
"""
import numpy as np
import pandas as pd


def conformal_quantile(y_cal, p_cal, alpha=0.1):
    y_cal, p_cal = np.asarray(y_cal), np.asarray(p_cal)
    scores = np.where(y_cal == 1, 1 - p_cal, p_cal)
    n = len(scores)
    level = min(1.0, np.ceil((n + 1) * (1 - alpha)) / n)
    return float(np.quantile(scores, level, method="higher"))


def prediction_sets(p, q):
    """Return a DataFrame with booleans contains_0 / contains_1 and a readable label."""
    p = np.asarray(p)
    c1 = (1 - p) <= q
    c0 = p <= q
    label = np.select([c0 & c1, c1, c0], ["uncertain", "churn", "stay"], default="empty")
    return pd.DataFrame({"contains_0": c0, "contains_1": c1, "set": label})


class MondrianConformal:
    def __init__(self, alpha=0.1):
        self.alpha = alpha
        self.q_ = {}

    def fit(self, y_cal, p_cal, groups):
        groups = np.asarray(groups)
        self.q_ = {g: conformal_quantile(np.asarray(y_cal)[groups == g],
                                         np.asarray(p_cal)[groups == g], self.alpha)
                   for g in np.unique(groups)}
        self.q_["__all__"] = conformal_quantile(y_cal, p_cal, self.alpha)
        return self

    def predict(self, p, groups):
        p, groups = np.asarray(p), np.asarray(groups)
        q = np.array([self.q_.get(g, self.q_["__all__"]) for g in groups])
        c1 = (1 - p) <= q
        c0 = p <= q
        label = np.select([c0 & c1, c1, c0], ["uncertain", "churn", "stay"], default="empty")
        return pd.DataFrame({"contains_0": c0, "contains_1": c1, "set": label})


def coverage(y, sets: pd.DataFrame):
    y = np.asarray(y)
    hit = np.where(y == 1, sets["contains_1"], sets["contains_0"])
    return float(np.mean(hit))


def disagreement(prob_matrix: pd.DataFrame):
    """Std-dev and range of predicted probabilities across models for each customer."""
    return pd.DataFrame({"prob_std": prob_matrix.std(axis=1),
                         "prob_range": prob_matrix.max(axis=1) - prob_matrix.min(axis=1)})
