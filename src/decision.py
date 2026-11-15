"""Turning probabilities into retention decisions.

IMPORTANT: none of the economic parameters below exist in the dataset. They are explicit,
user-configurable assumptions. Results are illustrations of a method, not measured savings.

Profit framework follows the Expected Maximum Profit (EMP) idea of Verbraken, Verbeke &
Baesens (2013, IEEE TKDE 25(5)): the success rate of a retention offer (gamma) is uncertain,
so it is treated as a Beta-distributed random variable and expected profit is integrated
over it. Their published reference parameters are CLV=200, incentive d=10, contact f=1,
gamma ~ Beta(6, 14) (mean 0.30).
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats


@dataclass
class CampaignAssumptions:
    clv: float = 200.0            # value kept if a would-be churner is retained
    incentive_cost: float = 10.0  # cost of the offer, paid by everyone who accepts it
    contact_cost: float = 1.0     # cost to contact one customer
    alpha: float = 6.0            # Beta prior on offer success rate gamma
    beta: float = 14.0

    @property
    def mean_success(self):
        return self.alpha / (self.alpha + self.beta)


def profit_curve(y, p, a: CampaignAssumptions, gamma=None):
    """Profit of contacting the top-k customers by score, for every k (k = 0..n).

    Targeted churner: retained with prob gamma -> gain gamma*(CLV - d) - f
    Targeted non-churner: assumed to accept the incentive -> cost d + f
    """
    gamma = a.mean_success if gamma is None else gamma
    y = np.asarray(y)[np.argsort(-np.asarray(p), kind="stable")]
    gain = np.where(y == 1, gamma * (a.clv - a.incentive_cost) - a.contact_cost,
                    -(a.incentive_cost + a.contact_cost))
    return np.concatenate([[0.0], np.cumsum(gain)])


def expected_max_profit(y, p, a: CampaignAssumptions, n_grid=200):
    """EMP: E_gamma[ max_k profit_k(gamma) ] per customer, and the expected optimal fraction."""
    qs = (np.arange(n_grid) + 0.5) / n_grid
    gammas = stats.beta.ppf(qs, a.alpha, a.beta)
    n = len(y)
    best, fracs = [], []
    for g in gammas:
        curve = profit_curve(y, p, a, gamma=g)
        k = int(np.argmax(curve))
        best.append(curve[k] / n)
        fracs.append(k / n)
    return {"emp_per_customer": float(np.mean(best)),
            "expected_target_fraction": float(np.mean(fracs))}


def customer_expected_value(p, value, a: CampaignAssumptions):
    """Expected net value of contacting one customer, given calibrated churn probability p and a
    customer-specific value (e.g. a balance-based proxy). Requires CALIBRATED probabilities."""
    p = np.asarray(p)
    value = np.asarray(value)
    return p * a.mean_success * (value - a.incentive_cost) - (1 - p) * a.incentive_cost - a.contact_cost


def value_proxy(df: pd.DataFrame, base_value=100.0, balance_margin=0.01, product_value=50.0):
    """Illustrative annual value proxy: base relationship value + a margin on balance + value per
    product. All three numbers are assumptions, not data."""
    return base_value + balance_margin * df["Balance"].to_numpy() + product_value * df["NumOfProducts"].to_numpy()


def select_under_budget(ev, budget, cost_per_contact):
    """With a uniform contact cost, the optimal knapsack solution is: contact customers in
    descending expected value while EV > 0 and budget remains."""
    ev = np.asarray(ev)
    max_contacts = int(budget // cost_per_contact) if cost_per_contact > 0 else len(ev)
    order = np.argsort(-ev, kind="stable")
    chosen = [i for i in order[:max_contacts] if ev[i] > 0]
    mask = np.zeros(len(ev), dtype=bool)
    mask[chosen] = True
    return mask


# ---------------------------------------------------------------------------------------------
# Campaign simulation, sensitivity (tornado) and Monte Carlo — added for v1.1.
# Every economic input is a USER ASSUMPTION; outputs are scenarios, not forecasts.
# ---------------------------------------------------------------------------------------------
DEFAULT_ASSUMPTIONS = {"budget": 20000.0, "contact_cost": 5.0, "incentive_cost": 50.0, "success_rate": 0.30,
                       "base_value": 100.0, "balance_margin": 0.01, "product_value": 50.0}


def campaign_result(p, balance, products, budget, contact_cost, incentive_cost, success_rate,
                    base_value, balance_margin, product_value, rule="ev"):
    """Who to contact and the expected result, under the stated assumptions.

    rule="ev": contact by expected net value (only EV > 0); rule="risk": contact the riskiest.
    Spend assumes every contacted non-churner accepts the incentive (conservative)."""
    p, balance, products = map(np.asarray, (p, balance, products))
    value = base_value + balance_margin * balance + product_value * products
    a = CampaignAssumptions(clv=float(value.mean()), incentive_cost=incentive_cost, contact_cost=contact_cost,
                            alpha=max(success_rate, 1e-6) * 20, beta=max(1 - success_rate, 1e-6) * 20)
    cost_each = contact_cost + incentive_cost
    if rule == "ev":
        ev = p * success_rate * (value - incentive_cost) - (1 - p) * incentive_cost - contact_cost
        chosen = select_under_budget(ev, budget, cost_each)
    else:
        n = int(budget // cost_each) if cost_each > 0 else len(p)
        chosen = np.zeros(len(p), dtype=bool)
        chosen[np.argsort(-p, kind="stable")[:n]] = True
    ps, vs = p[chosen], value[chosen]
    saves = float((ps * success_rate).sum())
    value_kept = float((ps * success_rate * vs).sum())
    spend = float(chosen.sum() * contact_cost + (ps * success_rate + (1 - ps)).sum() * incentive_cost)
    return {"contacts": int(chosen.sum()), "expected_churners": float(ps.sum()), "expected_saves": saves,
            "value_kept": value_kept, "spend": spend, "net": value_kept - spend, "mask": chosen, "assumptions": a}


def tornado(p, balance, products, base: dict, ranges: dict, rule="ev"):
    """One-at-a-time sensitivity: net value when each assumption is set to its low / high value
    while all others stay at base. Returns rows sorted by swing (largest first)."""
    base_net = campaign_result(p, balance, products, rule=rule, **base)["net"]
    rows = []
    for k, (lo, hi) in ranges.items():
        nets = []
        for v in (lo, hi):
            args = dict(base); args[k] = v
            nets.append(campaign_result(p, balance, products, rule=rule, **args)["net"])
        rows.append({"assumption": k, "low_value": lo, "high_value": hi, "net_at_low": nets[0],
                     "net_at_high": nets[1], "swing": abs(nets[1] - nets[0])})
    out = pd.DataFrame(rows).sort_values("swing", ascending=False).reset_index(drop=True)
    out.attrs["base_net"] = base_net
    return out


def monte_carlo(p, balance, products, base: dict, ranges: dict, n_sims=1000, seed=42, rule="ev"):
    """Sample every assumption uniformly within its range; return the distribution of net value.
    Fixed seed => reproducible. The spread reflects ASSUMPTION uncertainty only, not model error."""
    rng = np.random.default_rng(seed)
    nets = np.empty(n_sims)
    for i in range(n_sims):
        args = dict(base)
        for k, (lo, hi) in ranges.items():
            args[k] = float(rng.uniform(lo, hi))
        nets[i] = campaign_result(p, balance, products, rule=rule, **args)["net"]
    return nets
