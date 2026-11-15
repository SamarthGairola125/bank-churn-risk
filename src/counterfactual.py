"""Counterfactual finder: the smallest realistic change to ACTIONABLE inputs that moves the frozen
model's prediction below a target threshold.

Read every result as "what the model would predict if...", never "what would happen if...".
The model is observational; a counterfactual is not a causal promise.

Search space (all within ranges observed in training data; contextual inputs locked). Levers only
move in directions a bank could realistically pursue as a retention action (plausibility constraint):
  IsActiveMember  may go 0 -> 1 (re-engagement), never 1 -> 0
  NumOfProducts   may increase (cross-sell), never decrease
  HasCrCard       may go 0 -> 1, never 1 -> 0
  Balance         may increase to a training-data decile (deposit incentive), never decrease
A purely model-optimal search would happily suggest "empty the account" or "remove the credit card";
those are excluded because no retention team would or should do them.
Change cost: number of inputs changed (primary), then a normalised size of change (secondary).
"""
from itertools import product

import numpy as np
import pandas as pd

from . import config as C

LEVERS = ["IsActiveMember", "NumOfProducts", "HasCrCard", "Balance"]
LEVER_LABELS = {"IsActiveMember": "Active member", "NumOfProducts": "Number of products",
                "HasCrCard": "Credit card", "Balance": "Balance (€)"}


def balance_grid(train_balance: pd.Series | None = None) -> list[float]:
    if train_balance is None:
        lo, hi = C.INPUT_BOUNDS["Balance"]
        return [0.0, 50000.0, 100000.0, 125000.0, 150000.0, 200000.0]
    qs = np.unique(np.round(np.quantile(train_balance, np.linspace(0, 1, 11)), -3))
    return [float(q) for q in qs]


def _describe(base: pd.Series, new: pd.Series) -> list[str]:
    out = []
    for f in LEVERS:
        if base[f] != new[f]:
            if f == "Balance":
                out.append(f"Balance €{base[f]:,.0f} → €{new[f]:,.0f}")
            elif f in ("IsActiveMember", "HasCrCard"):
                yn = lambda v: "yes" if v else "no"  # noqa: E731
                out.append(f"{LEVER_LABELS[f]}: {yn(base[f])} → {yn(new[f])}")
            else:
                out.append(f"{LEVER_LABELS[f]}: {int(base[f])} → {int(new[f])}")
    return out


def find_counterfactuals(pipe, row: pd.DataFrame, threshold: float, balances: list[float] | None = None,
                         max_results: int = 5, max_changes: int = 3) -> pd.DataFrame:
    """Return up to `max_results` diverse counterfactuals that bring p below `threshold`.

    Columns: changes (list of str), n_changes, size, p_before, p_after, delta, inputs (dict).
    Empty frame if the customer is already below threshold or no combination succeeds.
    """
    base = row.iloc[0][C.RAW_FEATURES]
    p0 = float(pipe.predict_proba(row[C.RAW_FEATURES])[:, 1][0])
    balances = balances or balance_grid()
    bal_opts = sorted(set([float(base["Balance"])] + list(balances)))
    cands = []
    for act, prod, card, bal in product([0, 1], [1, 2, 3, 4], [0, 1], bal_opts):
        if act < base["IsActiveMember"] or prod < base["NumOfProducts"] or card < base["HasCrCard"] \
                or bal < base["Balance"]:
            continue                                   # only realistic retention directions
        cand = base.copy()
        cand["IsActiveMember"], cand["NumOfProducts"], cand["HasCrCard"], cand["Balance"] = act, prod, card, bal
        n = sum(cand[f] != base[f] for f in LEVERS)
        if n == 0 or n > max_changes:
            continue
        cands.append(cand)
    if not cands:
        return pd.DataFrame()
    X = pd.DataFrame(cands)[C.RAW_FEATURES]
    p = pipe.predict_proba(X)[:, 1]
    rng = C.INPUT_BOUNDS["Balance"][1]
    rows = []
    for (_, cand), pc in zip(X.iterrows(), p):
        if pc >= threshold:
            continue
        n = int(sum(cand[f] != base[f] for f in LEVERS))
        size = (abs(cand["NumOfProducts"] - base["NumOfProducts"]) / 3
                + abs(cand["IsActiveMember"] - base["IsActiveMember"])
                + abs(cand["HasCrCard"] - base["HasCrCard"])
                + abs(cand["Balance"] - base["Balance"]) / rng)
        rows.append({"changes": _describe(base, cand), "n_changes": n, "size": float(size),
                     "p_before": p0, "p_after": float(pc), "delta": float(pc - p0),
                     "inputs": {f: (float(cand[f]) if f == "Balance" else int(cand[f])) for f in LEVERS},
                     "levers": tuple(sorted(f for f in LEVERS if cand[f] != base[f]))})
    if not rows:
        return pd.DataFrame()
    res = pd.DataFrame(rows).sort_values(["n_changes", "size", "p_after"]).reset_index(drop=True)
    # diversity: keep the best counterfactual per distinct set of levers
    res = res.drop_duplicates("levers").head(max_results).reset_index(drop=True)
    return res.drop(columns="levers")
