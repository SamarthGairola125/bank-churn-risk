"""Automated checks for data, split, features, model bundle, decision maths, uncertainty and monitoring."""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import config as C  # noqa: E402
from src.data import load_raw, validate_scoring_input  # noqa: E402
from src.decision import CampaignAssumptions, profit_curve, select_under_budget  # noqa: E402
from src.features import FeatureEngineer, add_features  # noqa: E402
from src.monitoring import psi  # noqa: E402
from src.split import get_frames, load_split, make_split  # noqa: E402
from src.uncertainty import conformal_quantile, coverage, prediction_sets  # noqa: E402


@pytest.fixture(scope="module")
def df():
    return load_raw()


# ------------------------------------------------------------------ data
def test_dataset_profile(df):
    assert df.shape == (10000, 14)
    assert df.isna().sum().sum() == 0
    assert df["CustomerId"].is_unique
    assert df["Year"].nunique() == 1
    assert abs(df["Exited"].mean() - 0.2037) < 1e-4


def test_scoring_validation_catches_problems(df):
    good = df.sample(20, random_state=0)
    assert validate_scoring_input(good) == []
    bad = good.drop(columns=["Age"])
    assert "Missing required columns" in validate_scoring_input(bad)[0]
    bad = good.copy(); bad.loc[bad.index[0], "Geography"] = "Italy"
    assert any("Geography" in p for p in validate_scoring_input(bad))


# ------------------------------------------------------------------ split
def test_split_sizes_disjoint_complete(df):
    s = load_split()
    sizes = {k: len(v) for k, v in s.items()}
    assert sizes == C.SPLIT_SIZES
    all_ix = [i for v in s.values() for i in v]
    assert len(all_ix) == len(set(all_ix)) == len(df)


def test_split_preserves_churn_and_groups(df):
    for name, frame in get_frames(df).items():
        assert abs(frame.Exited.mean() - df.Exited.mean()) < 0.01, name
        assert abs((frame.Geography == "Germany").mean() - (df.Geography == "Germany").mean()) < 0.01, name
        assert abs((frame.Gender == "Female").mean() - (df.Gender == "Female").mean()) < 0.01, name


def test_split_is_reproducible(df):
    assert make_split(df) == load_split()


# ------------------------------------------------------------------ features
def test_feature_values():
    row = pd.DataFrame([{"CreditScore": 600, "Geography": "France", "Gender": "Male", "Age": 40, "Tenure": 0,
                         "Balance": 0.0, "NumOfProducts": 3, "HasCrCard": 1, "IsActiveMember": 0,
                         "EstimatedSalary": 999.0}])
    out = add_features(row)
    assert out.BalanceToSalaryRatio[0] == 0
    assert out.ProductDensity[0] == 3          # tenure 0 handled by +1
    assert out.ThreePlusProducts[0] == 1
    assert out.InactiveAge[0] == 40
    assert out.IsZeroBalance[0] == 1


def test_feature_engineer_is_stateless(df):
    fe = FeatureEngineer()
    a = fe.fit(df.head(100)).transform(df.tail(50))
    b = fe.fit(df.tail(500)).transform(df.tail(50))
    pd.testing.assert_frame_equal(a, b)


# ------------------------------------------------------------------ model bundle
@pytest.fixture(scope="module")
def bundle():
    return joblib.load(C.MODEL_DIR / "churn_bundle.joblib")


def test_bundle_reproduces_reported_test_auc(df, bundle):
    """The saved pipeline (used by the app) must reproduce the notebook's test result exactly."""
    test = get_frames(df)["batch2_test"]
    p = bundle["pipeline"].predict_proba(test[C.RAW_FEATURES])[:, 1]
    reported = json.loads((C.RESULTS_DIR / "03_modeling.json").read_text())["test"]["roc_auc"]
    assert abs(roc_auc_score(test.Exited, p) - reported) < 1e-9


def test_probabilities_valid_and_directionally_sensible(df, bundle):
    pipe = bundle["pipeline"]
    p = pipe.predict_proba(df.sample(500, random_state=1)[C.RAW_FEATURES])[:, 1]
    assert ((p >= 0) & (p <= 1)).all()
    base = df.iloc[[0]][C.RAW_FEATURES].copy()
    two, four = base.assign(NumOfProducts=2), base.assign(NumOfProducts=4)
    assert pipe.predict_proba(four)[:, 1][0] > pipe.predict_proba(two)[:, 1][0]


def test_identifiers_do_not_affect_predictions(df, bundle):
    rows = df.head(5)
    a = bundle["pipeline"].predict_proba(rows)[:, 1]
    b = bundle["pipeline"].predict_proba(rows.assign(CustomerId=0, Surname="X", Year=1999))[:, 1]
    np.testing.assert_allclose(a, b)


# ------------------------------------------------------------------ decision maths
def test_profit_curve_hand_calculation():
    a = CampaignAssumptions(clv=200, incentive_cost=10, contact_cost=1)
    curve = profit_curve([1, 0], [0.9, 0.1], a, gamma=0.5)
    assert curve[1] == pytest.approx(0.5 * 190 - 1)       # churner first
    assert curve[2] == pytest.approx(94 - 11)             # then non-churner


def test_budget_selection_respects_budget():
    ev = np.array([5, -1, 3, 8, 0.5])
    mask = select_under_budget(ev, budget=20, cost_per_contact=10)
    assert mask.sum() == 2 and mask[3] and mask[0]
    assert not select_under_budget(np.array([-1, -2]), 100, 1).any()


# ------------------------------------------------------------------ uncertainty
def test_conformal_coverage_on_calibrated_data():
    rng = np.random.default_rng(0)
    p = rng.uniform(0, 1, 20000); y = rng.binomial(1, p)
    q = conformal_quantile(y[:10000], p[:10000], alpha=0.1)
    sets = prediction_sets(p[10000:], q)
    assert coverage(y[10000:], sets) >= 0.89


# ------------------------------------------------------------------ monitoring
def test_psi_behaviour():
    rng = np.random.default_rng(0)
    x = rng.normal(0, 1, 5000)
    assert psi(x, rng.normal(0, 1, 5000)) < 0.02
    assert psi(x, rng.normal(1, 1, 5000)) > 0.25


# ------------------------------------------------------------------ v1.1 additions
def test_counterfactuals_cross_threshold_and_respect_bounds(df, bundle):
    from src.counterfactual import LEVERS, find_counterfactuals
    pipe, thr = bundle["pipeline"], bundle["meta"]["threshold"]
    p = pipe.predict_proba(df[C.RAW_FEATURES].head(400))[:, 1]
    row = df.head(400).iloc[[int(np.argmax((p > thr) & (p < 0.6)))]]
    res = find_counterfactuals(pipe, row, thr)
    assert len(res) > 0
    for _, r in res.iterrows():
        assert r.p_after < thr <= r.p_before
        x = row[C.RAW_FEATURES].copy()
        for k, v in r.inputs.items():
            x[k] = v
        assert abs(pipe.predict_proba(x)[:, 1][0] - r.p_after) < 1e-9          # recomputable
        for f in C.IMMUTABLE:                                                   # contextual inputs locked
            assert x[f].iloc[0] == row[f].iloc[0]
        for f in ("IsActiveMember", "NumOfProducts", "HasCrCard", "Balance"):   # realistic directions only
            assert x[f].iloc[0] >= row[f].iloc[0]
        lo, hi = C.INPUT_BOUNDS["Balance"]
        assert lo <= r.inputs["Balance"] <= hi and r.inputs["NumOfProducts"] in (1, 2, 3, 4)


def test_tornado_and_monte_carlo():
    from src.decision import DEFAULT_ASSUMPTIONS, campaign_result, monte_carlo, tornado
    rng = np.random.default_rng(1)
    p = rng.uniform(0, 1, 500); bal = rng.uniform(0, 2e5, 500); prod = rng.integers(1, 5, 500)
    r = campaign_result(p, bal, prod, **DEFAULT_ASSUMPTIONS)
    assert r["contacts"] * (DEFAULT_ASSUMPTIONS["contact_cost"] + DEFAULT_ASSUMPTIONS["incentive_cost"]) <= DEFAULT_ASSUMPTIONS["budget"]
    ranges = {"success_rate": (0.1, 0.5), "incentive_cost": (20, 80)}
    t = tornado(p, bal, prod, DEFAULT_ASSUMPTIONS, ranges)
    assert t.swing.is_monotonic_decreasing
    hi_success = t.set_index("assumption").loc["success_rate"]
    assert hi_success.net_at_high > hi_success.net_at_low                      # more success -> more value
    a = monte_carlo(p, bal, prod, DEFAULT_ASSUMPTIONS, ranges, n_sims=50, seed=3)
    b = monte_carlo(p, bal, prod, DEFAULT_ASSUMPTIONS, ranges, n_sims=50, seed=3)
    np.testing.assert_array_equal(a, b)


def test_campaign_result_matches_app_formula():
    """The app's inline campaign maths and src.decision.campaign_result must agree."""
    from src.decision import CampaignAssumptions, campaign_result, customer_expected_value, select_under_budget
    rng = np.random.default_rng(7)
    p = rng.uniform(0, 1, 800); bal = rng.uniform(0, 2e5, 800); prod = rng.integers(1, 5, 800)
    a = dict(budget=15000.0, contact_cost=4.0, incentive_cost=40.0, success_rate=0.35, base_value=120.0,
             balance_margin=0.012, product_value=60.0)
    value = a["base_value"] + a["balance_margin"] * bal + a["product_value"] * prod
    A = CampaignAssumptions(clv=float(value.mean()), incentive_cost=a["incentive_cost"], contact_cost=a["contact_cost"],
                            alpha=a["success_rate"] * 20, beta=(1 - a["success_rate"]) * 20)
    mask = select_under_budget(customer_expected_value(p, value, A), a["budget"], a["contact_cost"] + a["incentive_cost"])
    r = campaign_result(p, bal, prod, rule="ev", **a)
    np.testing.assert_array_equal(mask, r["mask"])
