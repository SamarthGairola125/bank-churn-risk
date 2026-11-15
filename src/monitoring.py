"""Data and prediction drift monitoring: PSI, KS, chi-square, plus controlled drift scenarios.

PSI conventions (industry rule of thumb, not a statistical test):
  < 0.10 stable · 0.10-0.25 moderate shift, investigate · > 0.25 significant shift.
"""
import numpy as np
import pandas as pd
from scipy import stats

from . import config as C


def psi(expected, actual, n_bins=10, eps=1e-4):
    expected, actual = np.asarray(expected, float), np.asarray(actual, float)
    if len(np.unique(expected)) <= 10:     # discrete variable: use its own categories
        cats = np.union1d(np.unique(expected), np.unique(actual))
        e = np.array([(expected == c).mean() for c in cats])
        a = np.array([(actual == c).mean() for c in cats])
    else:
        edges = np.unique(np.quantile(expected, np.linspace(0, 1, n_bins + 1)))
        edges[0], edges[-1] = -np.inf, np.inf
        e = np.histogram(expected, edges)[0] / len(expected)
        a = np.histogram(actual, edges)[0] / len(actual)
    e, a = np.clip(e, eps, None), np.clip(a, eps, None)
    return float(np.sum((a - e) * np.log(a / e)))


def psi_label(v):
    return "stable" if v < 0.10 else ("moderate" if v < 0.25 else "significant")


def drift_report(reference: pd.DataFrame, current: pd.DataFrame,
                 ref_scores=None, cur_scores=None) -> pd.DataFrame:
    rows = []
    for col in C.NUMERIC:
        ks = stats.ks_2samp(reference[col], current[col])
        v = psi(reference[col], current[col])
        rows.append({"feature": col, "type": "numeric", "psi": v, "status": psi_label(v),
                     "test": "KS", "statistic": ks.statistic, "p_value": ks.pvalue})
    for col in C.CATEGORICAL:
        cats = sorted(set(reference[col]) | set(current[col]))
        table = np.array([[(reference[col] == c).sum() for c in cats],
                          [(current[col] == c).sum() for c in cats]])
        chi = stats.chi2_contingency(table)
        ref_codes = reference[col].map({c: i for i, c in enumerate(cats)})
        cur_codes = current[col].map({c: i for i, c in enumerate(cats)})
        v = psi(ref_codes, cur_codes)
        rows.append({"feature": col, "type": "categorical", "psi": v, "status": psi_label(v),
                     "test": "chi-square", "statistic": chi.statistic, "p_value": chi.pvalue})
    if ref_scores is not None and cur_scores is not None:
        ks = stats.ks_2samp(ref_scores, cur_scores)
        v = psi(ref_scores, cur_scores)
        rows.append({"feature": "predicted_probability", "type": "score", "psi": v,
                     "status": psi_label(v), "test": "KS", "statistic": ks.statistic,
                     "p_value": ks.pvalue})
    return pd.DataFrame(rows)


def drift_scenarios(df: pd.DataFrame, seed=C.SEED) -> dict[str, pd.DataFrame]:
    """Synthetic shifts used to prove the monitors can actually detect change.
    Each scenario is a plausible business event, not a forecast."""
    rng = np.random.default_rng(seed)
    out = {"no_change (Batch 3 as is)": df.copy()}

    aging = df.copy()
    aging["Age"] = np.clip(aging["Age"] + 5, 18, 92)
    out["population ages 5 years"] = aging

    germany = df.copy()
    non_de = germany.index[germany["Geography"] != "Germany"]
    flip = rng.choice(non_de, size=int(0.3 * len(non_de)), replace=False)
    germany.loc[flip, "Geography"] = "Germany"
    germany.loc[flip, "Balance"] = np.where(germany.loc[flip, "Balance"] == 0,
                                            rng.uniform(30000, 180000, len(flip)),
                                            germany.loc[flip, "Balance"])
    out["expansion: more German customers"] = germany

    disengage = df.copy()
    act = disengage.index[disengage["IsActiveMember"] == 1]
    flip = rng.choice(act, size=int(0.25 * len(act)), replace=False)
    disengage.loc[flip, "IsActiveMember"] = 0
    out["engagement drop: 25% of actives go inactive"] = disengage

    rates = df.copy()
    rates["Balance"] = rates["Balance"] * 0.8
    out["balances fall 20%"] = rates
    return out
