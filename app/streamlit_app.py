"""Churn Risk Intelligence: decision-support app for retail-bank customer retention.

Tabs 1-4 are the four core modules required by the project brief (risk calculator, probability
distribution, feature importance dashboard, what-if simulator). Tabs 5-9 are extensions.
Every prediction goes through the single saved pipeline in models/churn_bundle.joblib, the same
object evaluated in the notebooks, so app and analysis cannot diverge.
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src import config as C  # noqa: E402
from src.data import load_raw, validate_scoring_input  # noqa: E402
from src.counterfactual import balance_grid, find_counterfactuals  # noqa: E402
from src.decision import CampaignAssumptions, customer_expected_value, monte_carlo, select_under_budget, tornado  # noqa: E402
from src.explain import explain_one, global_importance  # noqa: E402
from src.features import BRIEF_FEATURES, FEATURE_DESCRIPTIONS, add_features  # noqa: E402
from src.monitoring import drift_report  # noqa: E402
from src.uncertainty import MondrianConformal  # noqa: E402
from src.reliability import agreement_band, conformal_set, review_flag  # noqa: E402
from ui import (AMBER, AMBER_TEXT, BLUE, GREEN, GREY, NAVY, RED, TIER_COLORS, TIER_TEXT, badge, badge_legend,  # noqa: E402
                cards, chip, driver_row, flow, html, icon_array, inject_css, provenance, uncertainty_band)
import os  # noqa: E402

st.set_page_config(page_title="Churn Risk Intelligence", page_icon="📉", layout="wide")
inject_css()

DISCLAIMER = ("Scores are statistical estimates from one 2025 snapshot of 10,000 customers. "
              "They show associations, not causes, and support (not replace) human decisions.")
PLOT = dict(template="plotly_white", margin=dict(l=10, r=10, t=50, b=10))


# ---------------------------------------------------------------- loading (cached)
@st.cache_resource
def load_bundle():
    bundle = joblib.load(C.MODEL_DIR / "churn_bundle.joblib")
    personas = joblib.load(C.MODEL_DIR / "personas.joblib")
    conf = MondrianConformal(bundle["meta"]["conformal_alpha"])
    conf.q_ = bundle["meta"]["conformal_q"]
    return bundle["pipeline"], bundle["meta"], personas, conf, bundle["challengers"]


@st.cache_data
def load_reliability():
    return json.loads((C.MODEL_DIR / "reliability_v1.json").read_text())


WEB_APP_URL = os.environ.get("WEB_APP_URL", "")


@st.cache_data
def train_balances():
    split = json.loads((C.SPLIT_DIR / "split_indices.json").read_text())["indices"]
    return load_raw().loc[split["train"], "Balance"]


@st.cache_data
def load_results():
    return {f.stem: json.loads(f.read_text()) for f in C.RESULTS_DIR.glob("*.json")}


def assign_tier(p, meta):
    p = np.asarray(p)
    labels = np.empty(len(p), dtype=object)
    for lo, hi, name in meta["tiers"]:
        labels[(p >= lo) & (p < hi)] = name
    return labels


def persona_features(d):
    return pd.DataFrame({"Age": d.Age, "logBalance": np.log1p(d.Balance), "Products": d.NumOfProducts,
                         "Active": d.IsActiveMember, "Germany": (d.Geography == "Germany").astype(int),
                         "Female": (d.Gender == "Female").astype(int), "Tenure": d.Tenure})


def assign_persona(d, personas, meta):
    out = np.array(["Below risk threshold"] * len(d), dtype=object)
    hi = np.asarray(d["churn_probability"] >= meta["threshold"])
    if hi.any():
        lab = personas["kmeans"].predict(personas["scaler"].transform(persona_features(d.loc[hi])))
        out[hi] = [personas["names"][int(k)]["persona"] for k in lab]
    return out


def score_frame(df):
    pipe, meta, personas, conf, _ = load_bundle()
    out = df.copy()
    out["churn_probability"] = pipe.predict_proba(out[C.RAW_FEATURES])[:, 1]
    out["churn_flag"] = (out["churn_probability"] >= meta["threshold"]).astype(int)
    out["risk_tier"] = assign_tier(out["churn_probability"], meta)
    out["reliability"] = conf.predict(out["churn_probability"].values, out["Geography"].values)["set"].values
    out["persona"] = assign_persona(out, personas, meta)
    return out


@st.cache_data
def scored_book():
    df = score_frame(load_raw())
    split = json.loads((C.SPLIT_DIR / "split_indices.json").read_text())["indices"]
    df["split"] = ""
    for name, ix in split.items():
        df.loc[ix, "split"] = name
    df["AgeBand"] = pd.cut(df.Age, [17, 30, 40, 50, 60, 100], labels=["18-30", "31-40", "41-50", "51-60", "61+"]).astype(str)
    return df


@st.cache_data
def shap_importance():
    import shap
    _, _, _, _, ch = load_bundle()
    xgb = ch["xgboost"]
    sample = scored_book()
    sample = sample[sample.split != "train"].sample(800, random_state=C.SEED)
    Xt = xgb[:-1].transform(sample[C.RAW_FEATURES])
    sv = shap.TreeExplainer(xgb.steps[-1][1])(Xt)
    imp = pd.Series(np.abs(sv.values).mean(0), index=Xt.columns)
    return imp.groupby(lambda c: input_of(c)).sum().sort_values(ascending=False)


@st.cache_data
def pdp_curve(feature, grid):
    pipe, *_ = load_bundle()
    sample = scored_book().sample(400, random_state=C.SEED)[C.RAW_FEATURES]
    vals = []
    for v in grid:
        X = sample.copy(); X[feature] = v
        vals.append(pipe.predict_proba(X)[:, 1].mean())
    return pd.DataFrame({feature: grid, "avg_predicted_churn": vals})


# ---------------------------------------------------------------- plain-language helpers
INPUT_NAMES = {"NumOfProducts": "Number of products", "Age": "Age", "IsActiveMember": "Activity (active member)",
               "Geography": "Country", "Balance": "Account balance", "Gender": "Gender", "CreditScore": "Credit score",
               "EstimatedSalary": "Estimated salary", "Tenure": "Tenure", "HasCrCard": "Has credit card"}


def input_of(name):
    for raw in ["Geography", "Gender"]:
        if name.startswith(raw) or raw.lower() in name.lower() or name.startswith("Country"):
            return "Geography" if (name.startswith("Geography") or name.startswith("Country")) else raw
    return {"ThreePlusProducts": "NumOfProducts", "InactiveAge": "IsActiveMember", "3+ products flag": "NumOfProducts",
            "Number of products": "NumOfProducts", "Age if inactive (age x inactivity)": "IsActiveMember",
            "Active member": "IsActiveMember", "Credit score": "CreditScore", "Tenure (years)": "Tenure",
            "Estimated salary": "EstimatedSalary", "Has credit card": "HasCrCard"}.get(name, name)


def describe(label, r):
    """Turn a model term into a sentence about this customer."""
    if "×" in label:
        parts = [p.strip() for p in label.split("×")]
        return "Combination: " + " + ".join(describe(p, r) for p in parts)
    if label.startswith("Age if inactive"):
        return f"Inactive at age {r.Age}" if r.IsActiveMember == 0 else "Active member (age effect softened)"
    if label == "Age":
        return f"Age {r.Age}"
    if label in ("Number of products", "3+ products flag"):
        return f"Holds {r.NumOfProducts} product{'s' if r.NumOfProducts > 1 else ''}"
    if label == "Active member":
        return "Active member" if r.IsActiveMember == 1 else "Not an active member"
    if label.startswith("Country"):
        return f"Based in {r.Geography}"
    if label.startswith("Gender"):
        return f"Gender: {r.Gender}"
    if label == "Balance":
        return f"Balance €{r.Balance:,.0f}"
    if label == "Credit score":
        return f"Credit score {r.CreditScore}"
    if label == "Estimated salary":
        return f"Salary €{r.EstimatedSalary:,.0f}"
    if label.startswith("Tenure"):
        return f"{r.Tenure} years with the bank"
    if label == "Has credit card":
        return "Has a credit card" if r.HasCrCard else "No credit card"
    return label


def tier_color(t):
    return TIER_COLORS.get(t, GREY)


def customer_form(prefix, defaults=None):
    d = defaults or {"CreditScore": 650, "Geography": "Germany", "Gender": "Female", "Age": 52, "Tenure": 4,
                     "Balance": 115000.0, "NumOfProducts": 1, "HasCrCard": 1, "IsActiveMember": 0,
                     "EstimatedSalary": 90000.0}
    st.markdown("**👤 Who is the customer?**")
    c1, c2 = st.columns(2)
    geo = c1.selectbox("Country", C.GEOGRAPHIES, index=C.GEOGRAPHIES.index(d["Geography"]), key=f"{prefix}geo")
    gender = c2.selectbox("Gender", C.GENDERS, index=C.GENDERS.index(d["Gender"]), key=f"{prefix}gen")
    age = st.slider("Age", 18, 92, int(d["Age"]), key=f"{prefix}age")
    st.markdown("**🏦 Relationship with the bank**")
    c1, c2 = st.columns(2)
    products = c1.select_slider("Number of products", [1, 2, 3, 4], int(d["NumOfProducts"]), key=f"{prefix}prod")
    tenure = c2.slider("Years with bank", 0, 10, int(d["Tenure"]), key=f"{prefix}ten")
    c1, c2 = st.columns(2)
    active = c1.radio("Active member?", [1, 0], index=[1, 0].index(int(d["IsActiveMember"])),
                      format_func=lambda v: "Yes" if v else "No", horizontal=True, key=f"{prefix}act")
    card = c2.radio("Credit card?", [1, 0], index=[1, 0].index(int(d["HasCrCard"])),
                    format_func=lambda v: "Yes" if v else "No", horizontal=True, key=f"{prefix}card")
    st.markdown("**💶 Financial profile**")
    c1, c2 = st.columns(2)
    balance = c1.number_input("Balance (€)", 0.0, 260000.0, float(d["Balance"]), step=1000.0, key=f"{prefix}bal")
    salary = c2.number_input("Est. salary (€)", 0.0, 200000.0, float(d["EstimatedSalary"]), step=1000.0, key=f"{prefix}sal")
    credit = st.slider("Credit score", 350, 850, int(d["CreditScore"]), key=f"{prefix}cs")
    return pd.DataFrame([{"CreditScore": credit, "Geography": geo, "Gender": gender, "Age": age, "Tenure": tenure,
                          "Balance": balance, "NumOfProducts": products, "HasCrCard": card,
                          "IsActiveMember": active, "EstimatedSalary": salary}])


def risk_panel(p, tier, flag, thr):
    color, txt = tier_color(tier), TIER_TEXT.get(tier, "#fff")
    icons, k = icon_array(p, color=txt, rest="rgba(255,255,255,.28)" if txt == "#fff" else "rgba(15,30,61,.22)")
    html(f'<div class="big-risk" style="background:{color};color:{txt}">'
         f'<div class="lbl">Churn probability {badge("Estimated")}</div><div class="pct">{p:.0%}</div>'
         f'<div class="lbl">Risk tier: <b>{tier}</b> · Churn flag: <b>{"YES" if flag else "NO"}</b> '
         f'(threshold {thr:.1%})</div>{icons}'
         f'<div class="lbl">About <b>{k} out of 100</b> customers with this profile would be expected to leave.</div></div>')


# ---------------------------------------------------------------- app
pipe, meta, personas, conf, challengers = load_bundle()
R = load_results()
book = scored_book()
THR = meta["threshold"]
ci = meta["test_ci"]

tabs = st.tabs(["🏠 Home", "🧮 Risk Calculator", "📊 Distribution", "🔑 Feature Importance", "🔄 What-If",
                "🎯 Campaign", "📁 Batch Scoring", "⚖️ Model & Fairness", "📡 Monitoring", "🔬 Research",
                "🏛️ Governance & Learn"])

# ================================================================ HOME
with tabs[0]:
    html('<div class="hero"><h1>📉 Churn Risk Intelligence</h1>'
         '<p>Predicts which bank customers are likely to leave, explains why, and helps decide whom to contact '
         'first. Built on 10,000 European retail-bank customers (France · Germany · Spain).</p></div>')
    cards([
        ("🎯", "Ranking accuracy", f"{ci['roc_auc'][0]:.0%}",
         f"ROC-AUC on 1,500 unseen test customers (95% CI {ci['roc_auc'][1]:.0%}–{ci['roc_auc'][2]:.0%})", NAVY, "Observed"),
        ("🔎", "Leavers caught", f"{ci['recall'][0]:.0%}", f"Recall at threshold (CI {ci['recall'][1]:.0%}–{ci['recall'][2]:.0%})", RED, "Observed"),
        ("✅", "Flags that are right", f"{ci['precision'][0]:.0%}", f"Precision (CI {ci['precision'][1]:.0%}–{ci['precision'][2]:.0%})", GREEN, "Observed"),
        ("📈", "Top-10% power", f"{meta['test_metrics']['lift_at_10pct']:.1f}×",
         "The riskiest 10% churn at 4× the average rate and contain 41% of all leavers", AMBER_TEXT, "Observed"),
    ])
    c1, c2 = st.columns([1, 1.4])
    with c1:
        ia, k = icon_array(R["01_eda"]["quality"]["churn_rate"], color=RED)
        html(f'<div class="card"><div class="t">The starting point {badge("Observed")}</div>'
             f'<div class="v" style="color:{RED}">{k} in 100</div><div class="s">customers in the data left the bank '
             f'(2,037 of 10,000)</div>{ia}</div>')
    with c2:
        html(f'<div class="card"><div class="t">How to read every number in this app</div>'
             f'<div class="s" style="line-height:2">{badge_legend()}</div></div>')
        if WEB_APP_URL:
            st.link_button("🌐 Open the 3D web experience", WEB_APP_URL)
        else:
            st.caption("🌐 A companion 3D web experience lives in the repository's `web/` folder (same model, precomputed results).")
    html('<div class="section-title">How it works</div>')
    flow([("Customer data", "Age, products, activity, balance, country…"),
          ("Glass-box model", "Explainable Boosting Machine learns churn patterns"),
          ("Risk score", "Probability, tier, churn flag and a reliability check"),
          ("Explanation", "Which factors push this customer's risk up or down"),
          ("Action", "Who to contact first within a budget")])
    html('<div class="section-title">What drives churn: the four big signals</div>')
    seg = R["01_eda"]["segments"]
    prod = {str(s["NumOfProducts"]): s["churn_rate"] for s in seg["NumOfProducts"]}
    geo = {s["Geography"]: s["churn_rate"] for s in seg["Geography"]}
    aa = R["01_eda"]["age_activity"]
    cards([
        ("📦", "Product holding", f"{prod['2']:.0%} vs {prod['3']:.0%}",
         "Customers with 2 products rarely leave; those with 3+ almost always do (small group)", "#2D3748"),
        ("🎂", "Age", "Peaks 50–62", "Risk climbs steeply after 40, peaks in the 50s, then falls", "#2D3748"),
        ("💤", "Inactivity in later life", f"{aa['61+']['0']:.0%} vs {aa['61+']['1']:.0%}",
         "Inactive vs active customers aged 61+: engagement matters most for older customers", "#2D3748"),
        ("🇩🇪", "Germany", f"{geo['Germany']:.0%} vs {geo['France']:.0%}",
         "German customers leave about twice as often as French or Spanish ones", "#2D3748"),
    ])
    c1, c2 = st.columns([1.1, 1])
    with c1:
        html('<div class="section-title">Project brief: required modules</div>')
        for name, where in [("Customer churn risk calculator", "🧮 Risk Calculator"),
                            ("Probability distribution visualization", "📊 Distribution"),
                            ("Feature importance dashboard", "🔑 Feature Importance"),
                            ("What-if scenario simulator", "🔄 What-If"),
                            ("Input customer features · adjust engagement/product values · observe probability changes",
                             "🧮 + 🔄 tabs"),
                            ("Churn probability (0–1) and threshold-based churn flag", "every score"),
                            ("Accuracy, Precision, Recall, F1, ROC-AUC", "⚖️ Model & Fairness"),
                            ("Feature importance ranking, SHAP, partial dependence", "🔑 Feature Importance")]:
            html(f'<div class="check">✅<div><b>{name}</b><br><span class="muted">→ {where}</span></div></div>')
    with c2:
        html('<div class="section-title">Risk tiers across the customer book</div>')
        counts = pd.Series(book.risk_tier).value_counts().reindex(list(TIER_COLORS)).fillna(0)
        fig = go.Figure(go.Pie(labels=counts.index, values=counts.values, hole=.55,
                               marker=dict(colors=[TIER_COLORS[t] for t in counts.index]), sort=False))
        fig.update_layout(height=300, showlegend=True, margin=dict(l=0, r=0, t=10, b=0),
                          annotations=[dict(text=f"{len(book):,}<br>customers", showarrow=False, font_size=14)])
        st.plotly_chart(fig, width="stretch")
        html(" ".join(chip(f"{t}: {lo:.0%}–{min(hi, 1):.0%}", TIER_COLORS[t], TIER_TEXT[t]) for lo, hi, t in meta["tiers"]))
    st.info("💡 **Watch out for misleading dashboards:** zero-balance customers *look* safer (14% vs 24% churn), but "
            "only because Germany has no zero-balance customers and most of them hold 2 products. Compared like-for-like, "
            "they are slightly *more* likely to leave (a Simpson's paradox). See 🔬 Research.")
    st.caption(DISCLAIMER)

# ================================================================ 1. RISK CALCULATOR
with tabs[1]:
    st.subheader("🧮 Customer churn risk calculator")
    st.caption("Enter a customer's details. The score, explanation and recommended next step update instantly.")
    left, right = st.columns([1, 1.35], gap="large")
    with left:
        row = customer_form("calc_")
    p = float(pipe.predict_proba(row)[:, 1][0])
    tier = assign_tier([p], meta)[0]
    flag = p >= THR
    rel = conf.predict([p], row["Geography"].values)["set"].iloc[0]
    with right:
        risk_panel(p, tier, flag, THR)
        pct = (book["churn_probability"] < p).mean()
        relart = load_reliability()
        html('<div class="section-title">How sure is the model?</div>')
        level = st.select_slider("Coverage level for the reliability check", [0.80, 0.90, 0.95], value=0.90,
                                 format_func=lambda v: f"{v:.0%}", key="calc_cov")
        band = agreement_band(pipe, challengers, row).iloc[0]
        cset = conformal_set(p, row.Geography.iloc[0], relart["conformal_q"], level)
        flag_rev = review_flag(conformal_set(p, row.Geography.iloc[0], relart["conformal_q"], 0.90), band.band_width, relart["wide_band_threshold"])
        html(uncertainty_band(p, band.band_low, band.band_high, THR))
        html(f'<div class="muted">Amber range = estimates from the <b>4 equally accurate models</b> '
             f'({band.band_low:.0%}–{band.band_high:.0%}). Narrow = the models agree.</div>')
        set_txt = {"churn": ("🟢", "Confident: likely to leave"), "stay": ("🟢", "Confident: likely to stay"),
                   "uncertain": ("🟠", "Can't call it at this level"), "empty": ("🟠", "Unusual profile")}[cset]
        cards([("📍", "Position in the book", f"Top {max(1 - pct, 0.01):.0%}", f"Riskier than {pct:.0%} of all customers", BLUE, "Estimated"),
               (set_txt[0], f"Reliability at {level:.0%}", set_txt[1],
                "Conformal set: right about this often on average across customers, not a guarantee for one person", NAVY, "Estimated"),
               ("🧑‍💼" if flag_rev else "✅", "Human review", "Recommended" if flag_rev else "Not needed",
                "Flagged when the model can't decide at 90% or equally good models disagree widely "
                f"(flagged cases were wrong {relart['validation_flag_check']['error_rate_flagged']:.0%} of the time vs "
                f"{relart['validation_flag_check']['error_rate_not_flagged']:.0%} on validation)", AMBER_TEXT if flag_rev else GREEN)])
        html('<div class="section-title">Why this score?</div>')
        expl = explain_one(pipe, row, top=6)
        r0 = row.iloc[0]
        mx = expl.log_odds.abs().max()
        rows_html = "".join(driver_row(describe(lbl, r0), v, mx, v > 0) for lbl, v in expl.log_odds.items())
        html(rows_html)
        if flag:
            persona = assign_persona(row.assign(churn_probability=p), personas, meta)[0]
            action = next(v["suggested_action"] for v in personas["names"].values() if v["persona"] == persona)
            html(f'<div class="card" style="margin-top:12px;border-left:5px solid {tier_color(tier)}">'
                 f'<div class="t">🧭 Persona: {persona}</div><div class="s"><b>Suggested next step:</b> {action}</div></div>')
        else:
            html('<div class="card" style="margin-top:12px;border-left:5px solid #2F855A"><div class="t">🧭 No retention action needed</div>'
                 '<div class="s">Below the churn threshold: keep in normal service and monitor.</div></div>')
    html(provenance(f"Model: EBM v1 · bundle {load_reliability()['champion_bundle_sha256_16'][:8]} · threshold chosen on validation · "
                    f"reliability fitted on validation ({load_reliability()['fit_date']})"))
    with st.expander("🔬 Technical view: exact score breakdown (log-odds waterfall)"):
        names = ["Baseline"] + list(expl.index) + ["All other factors"]
        vals = [expl.attrs["intercept"]] + list(expl.log_odds) + [expl.attrs["other"]]
        fig = go.Figure(go.Waterfall(orientation="h", y=names, x=vals, measure=["absolute"] + ["relative"] * (len(vals) - 1),
                                     increasing={"marker": {"color": RED}}, decreasing={"marker": {"color": GREEN}}))
        fig.update_layout(height=380, yaxis=dict(autorange="reversed"), **PLOT,
                          title=f"The model adds these terms in log-odds; final probability {p:.1%}")
        st.plotly_chart(fig, width="stretch")
        st.caption("The model is additive, so these bars are its exact arithmetic, not an approximation.")
    with st.expander("🧩 Engineered features for this customer (from the project brief)"):
        fe = add_features(row, BRIEF_FEATURES + ["ThreePlusProducts", "InactiveAge"]).iloc[0]
        st.dataframe(pd.DataFrame({"feature": BRIEF_FEATURES + ["ThreePlusProducts", "InactiveAge"],
                                   "value": [round(float(fe[f]), 3) for f in BRIEF_FEATURES + ["ThreePlusProducts", "InactiveAge"]],
                                   "definition": [FEATURE_DESCRIPTIONS[f] for f in BRIEF_FEATURES + ["ThreePlusProducts", "InactiveAge"]],
                                   "used by final model": ["No (tested: no gain)"] * 4 + ["Yes", "Yes"]}),
                     hide_index=True, width="stretch")
        st.caption("All four features named in the brief were built and tested. None improved accuracy, so the final "
                   "model uses the two features that did (see 🔬 Research → feature ablation).")

# ================================================================ 2. PROBABILITY DISTRIBUTION
with tabs[2]:
    st.subheader("📊 Probability distribution")
    st.caption("How churn risk is spread across customers, and where it concentrates.")
    scope = st.radio("Customers shown", ["Entire book (10,000)", "Unseen customers only (4,000, not used in training)"], horizontal=True)
    b = book if scope.startswith("Entire") else book[book.split != "train"]
    exp_churn = b.churn_probability.sum()
    cards([("👥", "Customers", f"{len(b):,}", "in this view", BLUE),
           ("📉", "Expected leavers", f"{exp_churn:,.0f}", f"{exp_churn / len(b):.1%} of customers (sum of probabilities)", RED),
           ("🚩", "Flagged (churn flag = 1)", f"{(b.churn_probability >= THR).mean():.0%}", f"probability ≥ {THR:.0%}", "#C05621"),
           ("💶", "Balance held by flagged", f"€{b.loc[b.churn_probability >= THR, 'Balance'].sum() / 1e6:,.0f}m",
            "deposits sitting with at-risk customers", "#6B46C1")])
    c1, c2 = st.columns([1.6, 1])
    fig = px.histogram(b, x="churn_probability", color="risk_tier", nbins=40, color_discrete_map=TIER_COLORS,
                       category_orders={"risk_tier": list(TIER_COLORS)}, labels={"churn_probability": "Churn probability", "risk_tier": "Tier"})
    fig.add_vline(x=THR, line_dash="dash", annotation_text="churn flag threshold", annotation_position="top")
    fig.update_layout(title="Most customers are low risk; a long tail is very high risk", height=380, **PLOT)
    c1.plotly_chart(fig, width="stretch")
    tc = pd.Series(b.risk_tier).value_counts().reindex(list(TIER_COLORS)).fillna(0)
    fig = go.Figure(go.Pie(labels=tc.index, values=tc.values, hole=.55, sort=False, marker=dict(colors=[TIER_COLORS[t] for t in tc.index])))
    fig.update_layout(title="Customers by risk tier", height=380, **PLOT)
    c2.plotly_chart(fig, width="stretch")
    st.markdown("**Compare the risk distribution across groups**")
    by = st.selectbox("Group by", ["Geography", "NumOfProducts", "IsActiveMember", "AgeBand", "Gender"],
                      format_func=lambda c: {"Geography": "Country", "NumOfProducts": "Number of products",
                                             "IsActiveMember": "Active member (1 = yes)", "AgeBand": "Age band", "Gender": "Gender"}[c])
    c1, c2 = st.columns([1.4, 1])
    order = sorted(b[by].astype(str).unique())
    fig = px.box(b.assign(grp=b[by].astype(str)), x="grp", y="churn_probability", color="grp", points=False,
                 category_orders={"grp": order}, labels={"grp": by, "churn_probability": "Churn probability"})
    fig.update_layout(showlegend=False, height=360, title="Spread of predicted risk by group", **PLOT)
    c1.plotly_chart(fig, width="stretch")
    g = b.groupby(b[by].astype(str)).agg(mean_risk=("churn_probability", "mean"), customers=("churn_probability", "size")).reindex(order).reset_index()
    fig = px.bar(g, x=by, y="mean_risk", text=g.mean_risk.map("{:.0%}".format), color="mean_risk", color_continuous_scale="OrRd",
                 labels={"mean_risk": "Average risk"}, hover_data=["customers"])
    fig.update_layout(height=360, title="Average predicted risk", coloraxis_showscale=False, **PLOT)
    c2.plotly_chart(fig, width="stretch")
    srt = np.sort(b.churn_probability.values)[::-1]
    conc = pd.DataFrame({"pct_customers": np.arange(1, len(srt) + 1) / len(srt) * 100, "pct_expected": np.cumsum(srt) / srt.sum() * 100})
    top10 = conc.loc[conc.pct_customers >= 10, "pct_expected"].iloc[0]
    c1, c2 = st.columns([1.4, 1])
    fig = px.area(conc, x="pct_customers", y="pct_expected", labels={"pct_customers": "% of customers (riskiest first)", "pct_expected": "% of expected leavers"})
    fig.add_scatter(x=[0, 100], y=[0, 100], mode="lines", line=dict(dash="dot", color=GREY), name="random")
    fig.update_layout(height=320, title="Risk concentration curve", showlegend=False, **PLOT)
    c1.plotly_chart(fig, width="stretch")
    with c2:
        cards([("🎯", "Concentration", f"{top10:.0f}%", "of expected leavers sit in the riskiest 10% of customers. Focus there first.", RED)])
        st.caption("Expected leavers = sum of probabilities: an estimate of this bank's attrition, not a forecast of deposit outflows or systemic risk.")

# ================================================================ 3. FEATURE IMPORTANCE
with tabs[3]:
    st.subheader("🔑 Feature importance dashboard")
    st.caption("Which customer characteristics matter most, how they affect risk, and whether different models agree.")
    imp = global_importance(pipe)
    by_input = pd.Series(dtype=float)
    for t, v in imp.items():
        parts = [input_of(x.strip()) for x in t.split("×")]
        for q in parts:
            by_input[q] = by_input.get(q, 0) + v / len(parts)
    share = (by_input / by_input.sum()).sort_values()
    c1, c2 = st.columns([1.3, 1])
    fig = px.bar(x=share.values * 100, y=[INPUT_NAMES.get(i, i) for i in share.index], orientation="h",
                 text=[f"{v:.0%}" for v in share.values], labels={"x": "Share of the model's decisions (%)", "y": ""},
                 color=share.values, color_continuous_scale="Blues")
    fig.update_layout(height=420, title="Feature importance ranking (glass-box model)", coloraxis_showscale=False, **PLOT)
    c1.plotly_chart(fig, width="stretch")
    with c2:
        top3 = share.sort_values(ascending=False).head(3)
        cards([("🥇", INPUT_NAMES[top3.index[0]], f"{top3.iloc[0]:.0%}", "of the model's weight", BLUE),
               ("🥈", INPUT_NAMES[top3.index[1]], f"{top3.iloc[1]:.0%}", "of the model's weight", BLUE),
               ("🥉", INPUT_NAMES[top3.index[2]], f"{top3.iloc[2]:.0%}", "of the model's weight", BLUE)])
        st.caption("Importance = how much each input moves predictions on average. Interactions (e.g. balance × products) "
                   "are split between the inputs involved.")
    html('<div class="section-title">How each top factor changes risk (partial dependence)</div>')
    pdp = R["04_explainability"]["pdp"]
    c1, c2, c3 = st.columns(3)
    a = pd.DataFrame({"Age": list(map(int, pdp["Age"].keys())), "risk": list(pdp["Age"].values())})
    fig = px.area(a, x="Age", y="risk", labels={"risk": "Average predicted churn"})
    fig.update_layout(height=280, title="🎂 Age: peaks in the 50s", **PLOT)
    c1.plotly_chart(fig, width="stretch")
    pr = pd.DataFrame({"Products": list(pdp["NumOfProducts"].keys()), "risk": list(pdp["NumOfProducts"].values())})
    fig = px.bar(pr, x="Products", y="risk", text=pr.risk.map("{:.0%}".format), color="risk", color_continuous_scale="OrRd",
                 labels={"risk": "Average predicted churn"})
    fig.update_layout(height=280, title="📦 Products: 2 is safest, 3+ very risky", coloraxis_showscale=False, **PLOT)
    c2.plotly_chart(fig, width="stretch")
    ac = pd.DataFrame({"Status": ["Inactive", "Active"], "risk": [pdp["IsActiveMember"]["0"], pdp["IsActiveMember"]["1"]]})
    fig = px.bar(ac, x="Status", y="risk", text=ac.risk.map("{:.0%}".format), color="Status",
                 color_discrete_map={"Inactive": RED, "Active": GREEN}, labels={"risk": "Average predicted churn"})
    fig.update_layout(height=280, title="💤 Activity: inactive ≈ 2× risk", showlegend=False, **PLOT)
    c3.plotly_chart(fig, width="stretch")
    with st.expander("📐 Explore partial dependence for any numeric input"):
        feat = st.selectbox("Input", ["CreditScore", "Balance", "Tenure", "EstimatedSalary", "Age"], format_func=lambda c: INPUT_NAMES[c])
        grids = {"CreditScore": list(range(350, 851, 25)), "Balance": list(range(0, 250001, 12500)), "Tenure": list(range(0, 11)),
                 "EstimatedSalary": list(range(0, 200001, 10000)), "Age": list(range(18, 91, 3))}
        cur = pdp_curve(feat, grids[feat])
        fig = px.line(cur, x=feat, y="avg_predicted_churn", markers=True, labels={"avg_predicted_churn": "Average predicted churn"})
        fig.update_layout(height=320, **PLOT)
        st.plotly_chart(fig, width="stretch")
        st.caption("Partial dependence: set every customer's value to x, keep everything else, average the predictions. Flat lines = little influence.")
    html('<div class="section-title">SHAP analysis and cross-model agreement</div>')
    si = shap_importance()
    comp = pd.DataFrame({"Glass-box model (EBM)": by_input / by_input.sum(), "XGBoost (SHAP)": si / si.sum()}).fillna(0)
    comp = comp.sort_values("Glass-box model (EBM)", ascending=True)
    comp.index = [INPUT_NAMES.get(i, i) for i in comp.index]
    c1, c2 = st.columns([1.3, 1])
    fig = go.Figure()
    fig.add_bar(y=comp.index, x=comp.iloc[:, 0] * 100, name=comp.columns[0], orientation="h", marker_color=BLUE)
    fig.add_bar(y=comp.index, x=comp.iloc[:, 1] * 100, name=comp.columns[1], orientation="h", marker_color="#DD6B20")
    fig.update_layout(barmode="group", height=420, title="Two different model types agree on the drivers", xaxis_title="Share of importance (%)", **PLOT)
    c1.plotly_chart(fig, width="stretch")
    with c2:
        rho = R["04_explainability"]["rank_agreement"]["ebm_vs_xgb_shap"]
        cards([("🤝", "Rank agreement", f"{rho:.2f}", "Spearman correlation between the glass-box ranking and XGBoost SHAP ranking (1 = identical)", GREEN)])
        st.image(str(C.FIG_DIR / "16_shap_beeswarm_xgboost.png"), caption="SHAP summary (XGBoost challenger): each dot is a customer; red = high value of the input")

# ================================================================ 4. WHAT-IF
with tabs[4]:
    st.subheader("🔄 What-if scenario simulator")
    st.caption("Start from a customer, then change the engagement and product levers the bank can influence.")
    left, right = st.columns([1, 1.35], gap="large")
    with left:
        base = customer_form("wi_")
    p0 = float(pipe.predict_proba(base)[:, 1][0])
    with right:
        html('<div class="section-title">🎛️ Adjust engagement & product levers</div>')
        c1, c2 = st.columns(2)
        new = base.copy()
        new["IsActiveMember"] = c1.radio("Make active member?", [0, 1], index=int(base.IsActiveMember[0]),
                                         format_func=lambda v: "Active" if v else "Inactive", horizontal=True, key="wi_new_act")
        new["NumOfProducts"] = c2.select_slider("Products held", [1, 2, 3, 4], int(base.NumOfProducts[0]), key="wi_new_prod")
        c1, c2 = st.columns(2)
        new["HasCrCard"] = c1.radio("Credit card", [0, 1], index=int(base.HasCrCard[0]), format_func=lambda v: "Yes" if v else "No",
                                    horizontal=True, key="wi_new_card")
        new["Balance"] = c2.number_input("Balance (€)", 0.0, 260000.0, float(base.Balance[0]), step=5000.0, key="wi_new_bal")
        p1 = float(pipe.predict_proba(new)[:, 1][0])
        t0, t1 = assign_tier([p0], meta)[0], assign_tier([p1], meta)[0]
        i0, k0 = icon_array(p0, color=tier_color(t0))
        i1, k1 = icon_array(p1, color=tier_color(t1))
        delta = (p1 - p0) * 100
        arrow_col = GREEN if delta < -0.05 else (RED if delta > 0.05 else GREY)
        html(f'<div style="display:flex;gap:12px;align-items:stretch;margin-top:8px">'
             f'<div class="card"><div class="t">Today</div><div class="v" style="color:{tier_color(t0)}">{p0:.0%}</div>'
             f'<div class="s">{t0} risk · {k0} in 100 leave</div>{i0}</div>'
             f'<div style="align-self:center;font-size:30px;color:{arrow_col}">➜</div>'
             f'<div class="card"><div class="t">Scenario</div><div class="v" style="color:{tier_color(t1)}">{p1:.0%}</div>'
             f'<div class="s">{t1} risk · {k1} in 100 leave</div>{i1}</div></div>')
        if abs(delta) >= 0.05:
            html(f'<div class="card" style="border-left:5px solid {arrow_col}"><div class="t">Change: {delta:+.1f} percentage points</div>'
                 f'<div class="s">{"Risk falls" if delta < 0 else "Risk rises"} from {t0} to {t1}.</div></div>')
        if new["NumOfProducts"][0] >= 3 and base["NumOfProducts"][0] < 3:
            st.error("⚠️ Pushing this customer to 3+ products sharply *raises* estimated risk. In this data, heavy bundling goes with very high churn.")
        st.warning("These are model estimates with everything else held fixed, **not** proven effects of a campaign. "
                   "Measuring real effects needs a controlled experiment.")
    html(f'<div class="section-title">🧭 Smallest realistic changes that would clear the flag {badge("Estimated")}</div>')
    html('<span class="muted">Searches only realistic retention actions (activate, add a product, add a card, grow the balance) '
         'and keeps age, gender, country, tenure, salary and credit score fixed. Nothing is ever taken away from the customer.</span>')
    if p0 < THR:
        st.success(f"This customer is already below the churn-flag threshold ({p0:.0%} < {THR:.0%}). No change needed.")
    else:
        cfs = find_counterfactuals(pipe, base, THR, balances=balance_grid(train_balances()))
        if cfs.empty:
            st.warning("No combination of realistic actions brings this customer below the threshold in the model. "
                       "Their risk is driven mainly by factors the bank cannot change (age, country). "
                       "A relationship-manager conversation fits better than an automated offer.")
        else:
            for i, r in cfs.iterrows():
                chg = "".join(f'<span class="chg">{c}</span>' for c in r.changes)
                html(f'<div class="cf"><b>Option {i + 1}</b> · {r.n_changes} change{"s" if r.n_changes > 1 else ""} · '
                     f'model estimate <b>{r.p_before:.0%} → {r.p_after:.0%}</b><div style="margin-top:6px">{chg}</div></div>')
            st.caption("Read as: *the model would predict* this lower risk. It is not proof that making the change would keep "
                       "the customer. Ranked by fewest changes, then smallest change.")
    html('<div class="section-title">📈 Sensitivity curves for this customer</div>')
    c1, c2 = st.columns(2)
    ages = np.arange(18, 93)
    sweep = pd.concat([base.assign(Age=a, IsActiveMember=s) for s in [0, 1] for a in ages])
    sweep["p"] = pipe.predict_proba(sweep[C.RAW_FEATURES])[:, 1]
    sweep["Status"] = np.where(sweep.IsActiveMember == 1, "Active", "Inactive")
    fig = px.line(sweep, x="Age", y="p", color="Status", color_discrete_map={"Active": GREEN, "Inactive": RED},
                  labels={"p": "Churn probability"})
    fig.add_hline(y=THR, line_dash="dot", annotation_text="flag threshold")
    fig.update_layout(height=340, title="Risk across ages: active vs inactive", **PLOT)
    c1.plotly_chart(fig, width="stretch")
    prod = pd.concat([base.assign(NumOfProducts=n) for n in [1, 2, 3, 4]])
    prod["p"] = pipe.predict_proba(prod[C.RAW_FEATURES])[:, 1]
    prod["Products"] = prod["NumOfProducts"].astype(str)
    fig = px.bar(prod, x="Products", y="p", text=prod.p.map("{:.0%}".format), color="p", color_continuous_scale="OrRd",
                 labels={"p": "Churn probability"})
    fig.add_hline(y=THR, line_dash="dot")
    fig.update_layout(height=340, title="Risk by number of products", coloraxis_showscale=False, **PLOT)
    c2.plotly_chart(fig, width="stretch")

# ================================================================ 5. CAMPAIGN PLANNER
with tabs[5]:
    st.subheader("🎯 Retention campaign planner")
    html(f'{badge("Assumed")} <span class="muted">economic inputs</span> &nbsp; {badge("Estimated")} <span class="muted">churn probabilities</span>')
    st.warning("**Every money figure here is an assumption you set.** The dataset has no costs or customer values. "
               "Use this to compare strategies, not as a savings forecast.")
    c1, c2, c3 = st.columns(3)
    budget = c1.number_input("Campaign budget (€)", 0, 1_000_000, 20000, step=1000)
    contact = c1.number_input("Cost to contact one customer (€)", 0.0, 500.0, 5.0, step=1.0)
    incentive = c2.number_input("Incentive per accepting customer (€)", 0.0, 2000.0, 50.0, step=5.0)
    success = c2.slider("Offer success rate", 0.05, 0.8, 0.30, 0.05, help="Share of would-be leavers the offer keeps")
    base_val = c3.number_input("Base annual value per customer (€)", 0.0, 5000.0, 100.0, step=10.0)
    bal_margin = c3.slider("Net margin on balances (%)", 0.0, 3.0, 1.0, 0.1) / 100
    prod_val = c3.number_input("Annual value per product (€)", 0.0, 2000.0, 50.0, step=10.0)
    rule = st.radio("Prioritise customers by", ["Expected net value (risk × value)", "Churn risk only"], horizontal=True)
    pop = book[book.split != "train"].copy()
    pop["value"] = base_val + bal_margin * pop.Balance + prod_val * pop.NumOfProducts
    A = CampaignAssumptions(clv=float(pop["value"].mean()), incentive_cost=incentive, contact_cost=contact,
                            alpha=success * 20, beta=(1 - success) * 20)
    pop["ev"] = customer_expected_value(pop.churn_probability, pop["value"], A)
    cost_each = contact + incentive
    if rule.startswith("Expected"):
        chosen = select_under_budget(pop.ev.values, budget, cost_each)
    else:
        n = int(budget // cost_each) if cost_each else len(pop)
        chosen = np.zeros(len(pop), bool)
        chosen[np.argsort(-pop.churn_probability.values)[:n]] = True
    sel = pop[chosen]
    exp_saves = (sel.churn_probability * success).sum()
    exp_value = (sel.churn_probability * success * sel["value"]).sum()
    spend = len(sel) * contact + (sel.churn_probability * success + (1 - sel.churn_probability)).sum() * incentive
    flow([("Contact", f"{len(sel):,} customers"), ("Of whom at risk", f"≈ {sel.churn_probability.sum():,.0f} would leave"),
          ("Retained", f"≈ {exp_saves:,.0f} kept by the offer"), ("Value kept", f"≈ €{exp_value:,.0f}"),
          ("Net result", f"≈ €{exp_value - spend:,.0f} after costs")])
    st.caption("Population: the 4,000 customers not used in training. Spend assumes every contacted non-leaver accepts the incentive (conservative).")
    c1, c2 = st.columns(2)
    curves = []
    order = np.argsort(-pop.churn_probability.values)
    pp = pop.churn_probability.values[order]
    for g in [success * 0.5, success, min(success * 1.5, 0.95)]:
        gain = pp * g * (A.clv - incentive) - (1 - pp) * incentive - contact
        curves.append(pd.DataFrame({"pct_contacted": np.arange(1, len(pp) + 1) / len(pp) * 100,
                                    "expected_profit": np.cumsum(gain), "success rate": f"{g:.0%}"}))
    fig = px.line(pd.concat(curves), x="pct_contacted", y="expected_profit", color="success rate",
                  labels={"pct_contacted": "% contacted (riskiest first)", "expected_profit": "Expected profit (€)"})
    fig.add_hline(y=0, line_dash="dot")
    fig.update_layout(height=360, title="How far down the list is still worth it?", **PLOT)
    c1.plotly_chart(fig, width="stretch")
    if len(sel):
        fig = px.pie(sel, names="persona", hole=.5, title="Who is in the campaign? (personas)")
        fig.update_layout(height=360, **PLOT)
        c2.plotly_chart(fig, width="stretch")
        out = sel[["CustomerId", "Surname", "Geography", "Age", "NumOfProducts", "IsActiveMember", "Balance",
                   "churn_probability", "risk_tier", "reliability", "persona", "value", "ev"]].sort_values("ev", ascending=False)
        st.dataframe(out.head(200).style.format({"churn_probability": "{:.1%}", "Balance": "€{:,.0f}", "value": "€{:,.0f}", "ev": "€{:,.1f}"}),
                     width="stretch", height=300, hide_index=True)
        st.download_button("⬇️ Download campaign list (CSV)", out.to_csv(index=False), "campaign_list.csv", "text/csv")
    html(f'<div class="section-title">🌪️ Which assumption matters most? {badge("Assumed")} {badge("Simulated")}</div>')
    html('<span class="muted">Each assumption is varied between 50% and 150% of your value (success rate capped at 90%), budget fixed. '
         'Same calculation as above, repeated.</span>')
    base_assume = {"budget": float(budget), "contact_cost": float(contact), "incentive_cost": float(incentive),
                   "success_rate": float(success), "base_value": float(base_val), "balance_margin": float(bal_margin),
                   "product_value": float(prod_val)}
    rule_key = "ev" if rule.startswith("Expected") else "risk"
    ranges = {"success_rate": (max(0.02, success * 0.5), min(0.9, success * 1.5)),
              "incentive_cost": (incentive * 0.5, incentive * 1.5), "contact_cost": (contact * 0.5, contact * 1.5),
              "base_value": (base_val * 0.5, base_val * 1.5), "balance_margin": (bal_margin * 0.5, bal_margin * 1.5),
              "product_value": (prod_val * 0.5, prod_val * 1.5)}
    names = {"success_rate": "Offer success rate", "incentive_cost": "Incentive cost", "contact_cost": "Contact cost",
             "base_value": "Base customer value", "balance_margin": "Margin on balances", "product_value": "Value per product"}
    sim_args = (pop.churn_probability.values, pop.Balance.values, pop.NumOfProducts.values)
    tor = tornado(*sim_args, base_assume, ranges, rule=rule_key)
    base_net = tor.attrs["base_net"]
    c1, c2 = st.columns(2)
    lab = [names[a] for a in tor.assumption][::-1]
    fig = go.Figure()
    fig.add_bar(y=lab, x=(tor.net_at_low - base_net)[::-1], base=base_net, orientation="h", name="assumption at its low end",
                marker_color="#A0AEC0")
    fig.add_bar(y=lab, x=(tor.net_at_high - base_net)[::-1], base=base_net, orientation="h", name="assumption at its high end",
                marker_color=AMBER)
    fig.add_vline(x=base_net, line_color=NAVY, annotation_text="your scenario")
    fig.update_layout(barmode="overlay", height=360, title="Net result is most sensitive to the top bars",
                      xaxis_title="Net result (€)", legend=dict(orientation="h", y=-0.25), **PLOT)
    c1.plotly_chart(fig, width="stretch")
    sims = monte_carlo(*sim_args, base_assume, ranges, n_sims=300, seed=42, rule=rule_key)
    p_loss = float((sims < 0).mean())
    fig = px.histogram(x=sims, nbins=40, labels={"x": "Net result (€)"}, color_discrete_sequence=[NAVY])
    fig.add_vline(x=0, line_dash="dot", line_color=RED, annotation_text="break-even")
    fig.update_layout(height=360, title="300 simulated campaigns, every assumption uncertain", yaxis_title="simulations", **PLOT)
    c2.plotly_chart(fig, width="stretch")
    cards([("📊", "Median net result", f"€{np.median(sims):,.0f}",
            f"middle 80% of simulations: €{np.percentile(sims, 10):,.0f} to €{np.percentile(sims, 90):,.0f}", NAVY),
           ("⚠️", "Chance of losing money", f"{p_loss:.0%}", "share of simulations below break-even", RED if p_loss > 0.2 else GREEN),
           ("🥇", "Most influential assumption", names[tor.assumption.iloc[0]], "validate this one before launching", AMBER_TEXT)])
    st.caption("The spread reflects uncertainty in *your assumptions only*, not model error. Fixed random seed (42), so results are reproducible.")
    st.info("Highest risk ≠ most savable. Keep a random control group to measure the true effect of the offer.")

# ================================================================ 6. BATCH SCORING
with tabs[6]:
    st.subheader("📁 Batch scoring")
    flow([("Download template", "or use your own CSV"), ("Upload", "columns checked automatically"),
          ("Score", "probability, flag, tier, reliability, persona"), ("Download", "ranked results")])
    template = load_raw().sample(25, random_state=1)[["CustomerId"] + C.RAW_FEATURES]
    st.download_button("⬇️ Download template / sample file", template.to_csv(index=False), "scoring_template.csv", "text/csv")
    st.caption("Required columns: " + ", ".join(C.RAW_FEATURES) + ". Extra columns (e.g. CustomerId) are kept.")
    up = st.file_uploader("Upload customers to score", type="csv")
    if up is not None:
        try:
            new_df = pd.read_csv(up)
        except Exception as e:  # noqa: BLE001
            st.error(f"Could not read the file: {e}")
            new_df = None
        if new_df is not None:
            problems = validate_scoring_input(new_df)
            blocking = [q for q in problems if not q.endswith("extrapolations")]
            for q in problems:
                (st.error if q in blocking else st.warning)(q)
            if not blocking:
                res = score_frame(new_df).sort_values("churn_probability", ascending=False)
                cards([("📄", "Rows scored", f"{len(res):,}", "", BLUE), ("🚩", "Flagged", f"{res.churn_flag.mean():.0%}", "churn flag = 1", RED),
                       ("📉", "Average risk", f"{res.churn_probability.mean():.0%}", "", "#C05621"),
                       ("🟠", "Needs human review", f"{(res.reliability == 'uncertain').mean():.0%}", "uncertain scores", GREY)])
                st.dataframe(res.style.format({"churn_probability": "{:.1%}"}), width="stretch", height=350, hide_index=True)
                st.download_button("⬇️ Download ranked results", res.to_csv(index=False), "scored_customers.csv", "text/csv")

# ================================================================ 7. MODEL & FAIRNESS
with tabs[7]:
    st.subheader("⚖️ Model quality & fairness")
    tm = meta["test_metrics"]
    html('<div class="section-title">Brief evaluation metrics: sealed test set (1,500 customers, used once)</div>')
    cards([("✔️", "Accuracy", f"{tm['accuracy']:.1%}", "vs 79.6% for a model that predicts nobody leaves", BLUE),
           ("🎯", "Precision", f"{ci['precision'][0]:.1%}", f"95% CI {ci['precision'][1]:.0%}–{ci['precision'][2]:.0%}", GREEN),
           ("🔎", "Recall", f"{ci['recall'][0]:.1%}", f"95% CI {ci['recall'][1]:.0%}–{ci['recall'][2]:.0%}", RED),
           ("⚖️", "F1-score", f"{ci['f1'][0]:.3f}", f"95% CI {ci['f1'][1]:.2f}–{ci['f1'][2]:.2f}", "#6B46C1"),
           ("📈", "ROC-AUC", f"{ci['roc_auc'][0]:.3f}", f"95% CI {ci['roc_auc'][1]:.3f}–{ci['roc_auc'][2]:.3f}", "#2D3748")])
    cmp = pd.DataFrame(R["03_modeling"]["comparison"])
    cmp["model"] = cmp.model.map({"ebm": "EBM (glass-box) ✔ chosen", "hist_gradient_boosting": "Gradient boosting",
                                  "xgboost": "XGBoost", "random_forest": "Random forest",
                                  "logistic_regression": "Logistic regression", "decision_tree": "Decision tree"})
    c1, c2 = st.columns([1.3, 1])
    fig = px.bar(cmp.sort_values("roc_auc"), x="roc_auc", y="model", orientation="h", text=cmp.sort_values("roc_auc").roc_auc.map("{:.3f}".format),
                 color="equivalent_to_best", color_discrete_map={True: BLUE, False: "#CBD5E0"},
                 labels={"roc_auc": "ROC-AUC (validation)", "model": "", "equivalent_to_best": "Statistically tied with best"})
    fig.update_xaxes(range=[0.8, 0.9])
    fig.update_layout(height=340, title="Six models compared: the top four are statistically tied", **PLOT)
    c1.plotly_chart(fig, width="stretch")
    with c2:
        st.markdown("**Why the glass-box EBM was chosen:** tied with the best on accuracy, plus the best expected campaign profit, "
                    "the most reliable probabilities (lowest Brier score), and exact explanations.")
        st.dataframe(cmp[["model", "roc_auc", "pr_auc", "brier", "emp_per_customer"]].rename(columns={"emp_per_customer": "profit index"})
                     .style.format({"roc_auc": "{:.3f}", "pr_auc": "{:.3f}", "brier": "{:.4f}", "profit index": "{:.2f}"}),
                     hide_index=True, width="stretch")
    html('<div class="section-title">Choose your own threshold (validation data)</div>')
    val = book[book.split == "batch1_validation"]
    c1, c2 = st.columns([1, 1])
    with c1:
        t_sel = st.slider("Flag customers with probability ≥", 0.05, 0.90, float(THR), 0.005)
        yv, pv = val.Exited.values, val.churn_probability.values
        fl = pv >= t_sel
        tp, fp, fn = int((fl & (yv == 1)).sum()), int((fl & (yv == 0)).sum()), int((~fl & (yv == 1)).sum())
        cards([("✅", "Leavers caught", f"{tp}", f"recall {tp / max(tp + fn, 1):.0%}", GREEN),
               ("⚠️", "False alarms", f"{fp}", f"precision {tp / max(tp + fp, 1):.0%}", "#C05621"),
               ("❌", "Leavers missed", f"{fn}", f"{fl.mean():.0%} of customers flagged", RED)])
    bins = pd.qcut(pv, 10, duplicates="drop")
    calib = pd.DataFrame({"p": pv, "y": yv, "b": bins}).groupby("b", observed=True).agg(pred=("p", "mean"), obs=("y", "mean")).reset_index(drop=True)
    fig = px.scatter(calib, x="pred", y="obs", labels={"pred": "Predicted probability", "obs": "Actual churn rate"})
    fig.add_shape(type="line", x0=0, y0=0, x1=1, y1=1, line=dict(dash="dot", color=GREY))
    fig.update_traces(marker=dict(size=11, color=BLUE))
    fig.update_layout(height=330, title="Calibration: when it says 30%, about 30% leave", **PLOT)
    c2.plotly_chart(fig, width="stretch")
    html('<div class="section-title">Fairness audit (test set)</div>')
    fg = pd.DataFrame(R["04_explainability"]["fairness_test"]["Gender"])
    fgeo = pd.DataFrame(R["04_explainability"]["fairness_test"]["Geography"])
    c1, c2 = st.columns(2)
    for col, df_, title in [(c1, fg, "By gender"), (c2, fgeo, "By country")]:
        m = df_.melt(id_vars="group", value_vars=["churn_rate", "tpr_recall", "fpr"], var_name="metric")
        m["metric"] = m.metric.map({"churn_rate": "Actual churn rate", "tpr_recall": "Leavers caught (recall)", "fpr": "False-alarm rate"})
        fig = px.bar(m, x="metric", y="value", color="group", barmode="group", text=m.value.map("{:.0%}".format), labels={"value": "", "metric": ""})
        fig.update_layout(height=330, title=title, **PLOT)
        col.plotly_chart(fig, width="stretch")
    html(f'<div class="section-title">Are the gaps real? Subgroup metrics with 95% intervals {badge("Observed")}</div>')
    sub = pd.DataFrame(R["07_subgroup_intervals"]["rows"])
    attr = st.radio("Compare groups by", ["Gender", "Geography", "AgeBand"], horizontal=True, key="f6_attr",
                    format_func=lambda a: {"Gender": "Gender", "Geography": "Country", "AgeBand": "Age band"}[a])
    sd = sub[(sub.attribute == attr) & sub.metric.isin(["recall", "false_alarm_rate"])].copy()
    sd["label"] = sd.group + sd.apply(lambda r: f" (n={r.n}" + (", small ⚠" if r.small_group else "") + ")", axis=1)
    sd["metric"] = sd.metric.map({"recall": "Leavers caught (recall)", "false_alarm_rate": "False-alarm rate"})
    fig = go.Figure()
    for mname, col in [("Leavers caught (recall)", BLUE), ("False-alarm rate", AMBER_TEXT)]:
        d = sd[sd.metric == mname]
        fig.add_trace(go.Scatter(x=d.value, y=d.label, mode="markers", name=mname, marker=dict(size=12, color=col,
                      symbol="circle" if col == BLUE else "diamond"),
                      error_x=dict(type="data", symmetric=False, array=d.ci_high - d.value, arrayminus=d.value - d.ci_low, thickness=2)))
    fig.update_layout(height=120 + 45 * sd.group.nunique(), xaxis=dict(range=[0, 1], tickformat=".0%", title="Rate (95% bootstrap CI)"),
                      title="Overlapping intervals = the gap may be chance; ⚠ = fewer than 150 customers", **PLOT)
    st.plotly_chart(fig, width="stretch")
    ga = R["04_explainability"]["gender_ablation"]
    st.info(f"**Finding:** the model catches leavers equally well for women and men. Women get more false alarms because more of them "
            f"actually leave. Removing gender from the model shrinks the false-alarm gap ({ga['with Gender']['fpr_gap']:.3f} → "
            f"{ga['without Gender']['fpr_gap']:.3f}) but makes probabilities less accurate by gender (calibration gap "
            f"{ga['with Gender']['calibration_gap']:.3f} → {ga['without Gender']['calibration_gap']:.3f}). This is a policy choice for compliance.")
    with st.expander("Full fairness tables (gender, country, age band)"):
        for col in ["Gender", "Geography", "AgeBand"]:
            st.markdown(f"*By {col}*")
            st.dataframe(pd.DataFrame(R["04_explainability"]["fairness_test"][col]).style.format(
                {c: "{:.3f}" for c in ["churn_rate", "mean_predicted", "flag_rate", "tpr_recall", "fpr", "precision", "roc_auc", "ece"]}),
                hide_index=True, width="stretch")

# ================================================================ 8. MONITORING
with tabs[8]:
    st.subheader("📡 Monitoring & drift")
    perf = pd.DataFrame(R["05_monitoring"]["performance"])
    cards([("🧪", "Validation AUC", f"{perf.loc['roc_auc'].iloc[0]:.3f}", "used to choose the model", GREY),
           ("🔒", "Test AUC", f"{perf.loc['roc_auc'].iloc[1]:.3f}", "sealed, used once", BLUE),
           ("📡", "Monitoring AUC", f"{perf.loc['roc_auc'].iloc[2]:.3f}", "1,000 customers held back until the end", GREEN)])
    html(f'{badge("Observed")} <span class="muted">monitoring batch</span> &nbsp; {badge("Simulated")} '
         f'<span class="muted">injected drift scenarios</span> &nbsp; <span class="muted">⚠ The monitoring batch comes from the same 2025 '
         f'snapshot as training, so "stable" proves only that the alarms stay quiet without real change.</span>')
    drift = pd.DataFrame(R["05_monitoring"]["drift_batch3"])
    c1, c2 = st.columns([1.2, 1])
    fig = px.bar(drift, x="psi", y="feature", orientation="h", color="status",
                 color_discrete_map={"stable": GREEN, "moderate": "#B7791F", "significant": RED}, labels={"psi": "Population Stability Index"})
    fig.add_vline(x=0.10, line_dash="dot", annotation_text="investigate")
    fig.update_xaxes(range=[0, 0.3])
    fig.update_layout(height=380, title="Monitoring batch vs training: everything stable", **PLOT)
    c1.plotly_chart(fig, width="stretch")
    sc = pd.DataFrame(R["05_monitoring"]["scenarios"])
    fig = px.bar(sc, x="max_feature_psi", y="scenario", orientation="h", color="max_feature_psi", color_continuous_scale="OrRd",
                 labels={"max_feature_psi": "Largest feature PSI", "scenario": ""})
    fig.add_vline(x=0.10, line_dash="dot")
    fig.update_layout(height=380, title="Can the alarms detect injected changes? (SIMULATED scenarios)", coloraxis_showscale=False, **PLOT)
    c2.plotly_chart(fig, width="stretch")
    st.warning("Finding: the standard PSI alarm **missed** a 25% drop in active members (PSI 0.07 < 0.10); a statistical test caught it. "
               "Recommendation: monitor with both, plus the average predicted churn rate.")
    with st.expander("Check your own new batch for drift"):
        up2 = st.file_uploader("Upload a CSV of new customers (same columns as batch scoring)", type="csv", key="drift_up")
        if up2 is not None:
            cur = pd.read_csv(up2)
            problems = [q for q in validate_scoring_input(cur) if not q.endswith("extrapolations")]
            if problems:
                for q in problems:
                    st.error(q)
            else:
                trn = book[book.split == "train"]
                rep = drift_report(trn, cur, trn.churn_probability.values, score_frame(cur).churn_probability.values)
                st.dataframe(rep.style.format({"psi": "{:.4f}", "statistic": "{:.3f}", "p_value": "{:.4f}"}), hide_index=True, width="stretch")

# ================================================================ 9. RESEARCH
with tabs[9]:
    st.subheader("🔬 Research findings")
    ht = pd.DataFrame(R["01_eda"]["hypotheses"])
    icon = lambda v: "✅" if v.startswith("Supported") else ("❌" if v.startswith("Rejected") else "➖")  # noqa: E731
    html('<div class="section-title">Ten hypotheses, written down before looking at the data</div>')
    html("".join(f'<div class="check">{icon(r.verdict)}<div><b>{r.id}: {r.hypothesis}</b><br>'
                 f'<span class="muted">{r.verdict} · effect size {r.effect_size:.2f} · p (Holm) {r.p_holm:.3f}</span></div></div>'
                 for r in ht.itertuples()))
    html('<div class="section-title">The zero-balance paradox</div>')
    zor = pd.DataFrame(R["01_eda"]["zero_balance_odds_ratios"]).T.reset_index()
    zor["label"] = ["Raw", "+ country", "+ country + products", "+ everything"]
    c1, c2 = st.columns([1.3, 1])
    fig = px.scatter(zor, x="label", y="odds_ratio", error_y=zor.ci_high - zor.odds_ratio, error_y_minus=zor.odds_ratio - zor.ci_low,
                     labels={"label": "Model", "odds_ratio": "Odds ratio (zero vs positive balance)"})
    fig.add_hline(y=1, line_dash="dot", annotation_text="no effect")
    fig.update_traces(marker=dict(size=13, color=BLUE))
    fig.update_layout(height=340, title="Below 1 = looks safer · above 1 = riskier", **PLOT)
    c1.plotly_chart(fig, width="stretch")
    c2.markdown("**Simpson's paradox.** Raw data says zero-balance customers are safer. But Germany (highest churn) has no "
                "zero-balance customers, and most zero-balance customers hold 2 products (the safest group). Comparing like with "
                "like flips the direction: zero balance goes with slightly *higher* churn. Lesson: don't trust single-variable dashboards.")
    html('<div class="section-title">Do the brief\'s engineered features help?</div>')
    abl = pd.DataFrame(R["02_features"]["ablation"])
    a = abl[abl.config.str.startswith("+ ")].copy()
    a["feature"] = a.config.str[2:]
    a["model"] = a.model.map({"logistic_regression": "Logistic regression", "hist_gradient_boosting": "Gradient boosting"})
    fig = px.bar(a, x="delta_auc_vs_raw", y="feature", color="model", barmode="group", orientation="h",
                 labels={"delta_auc_vs_raw": "Accuracy gain (Δ ROC-AUC) when added", "feature": ""}, color_discrete_sequence=[BLUE, "#DD6B20"])
    fig.update_layout(height=380, title="Only ThreePlusProducts and InactiveAge earn their place", **PLOT)
    st.plotly_chart(fig, width="stretch")
    figs = sorted(C.FIG_DIR.glob("*.png"))
    pick = st.selectbox("Browse all analysis figures", [f.stem for f in figs])
    st.image(str(C.FIG_DIR / f"{pick}.png"))

# ================================================================ 10. GOVERNANCE & LEARN
with tabs[10]:
    st.subheader("🏛️ Governance & Learn")
    st.caption("How the model was built and governed, what every term means, and how to defend the key decisions.")
    rel = load_reliability()
    tm = meta["test_metrics"]
    flow([("Raw data", "10,000 customers · 14 columns"), ("Split first", "6,000 / 1,500 / 1,500 / 1,000 · seed 42"),
          ("Features", "raw inputs + 3+ products + inactive × age"), ("6 models", "tuned with 5-fold CV on training only"),
          ("Selection rule", "fixed in advance, on validation"), ("Sealed test", f"used once: ROC-AUC {ci['roc_auc'][0]:.3f}"),
          ("Reliability", "conformal sets + model agreement")])
    html(provenance(f"Model: EBM v1 · bundle sha256 {rel['champion_bundle_sha256_16']} · split sha256 {rel['split_sha256_16']} · "
                    f"threshold {THR:.3f} · seed {rel['seed']} · scikit-learn 1.9.1 · interpret 0.7.8"))
    g1, g2, g3, g4 = st.tabs(["📄 Model card", "🧾 Decision log", "📖 Glossary", "🎤 Interview prep"])
    with g1:
        st.markdown((ROOT / "docs" / "model_card.md").read_text())
    with g2:
        st.markdown((ROOT / "docs" / "decision_log.md").read_text())
        with st.expander("Innovation backlog"):
            st.markdown((ROOT / "docs" / "innovation_backlog.md").read_text())
    with g3:
        q = st.text_input("Search the glossary", "", key="gloss_q")
        GLOSSARY = {
            "Churn": "A customer leaving the bank (Exited = 1).",
            "Churn probability": "The model's estimate that a customer leaves. Calibrated: 30% means about 30 in 100 similar customers leave.",
            "Churn flag": f"Yes/no label: probability ≥ {THR:.1%}, the threshold that maximised F1 on validation data.",
            "ROC-AUC": "Chance the model ranks a random leaver above a random stayer. 0.5 = coin flip, 1 = perfect.",
            "PR-AUC": "Average precision across thresholds; more informative than ROC-AUC when leavers are the minority (20%).",
            "Precision": "Of customers flagged, the share who really left. Low precision means wasted outreach.",
            "Recall": "Of customers who left, the share the model flagged. Low recall means missed leavers.",
            "F1-score": "Harmonic mean of precision and recall; balances the two.",
            "Accuracy": "Share of all predictions that are right. Misleading here: predicting 'nobody leaves' already scores about 80%.",
            "Calibration": "Whether predicted probabilities match observed rates (checked with reliability curves and ECE).",
            "Brier score": "Average squared error of the probabilities; lower is better. Rewards honest probabilities.",
            "EBM (Explainable Boosting Machine)": "A glass-box model: the score is the sum of one learned curve per input plus a few pairwise interactions, so every prediction can be broken down exactly.",
            "SHAP": "Splits a prediction into contributions from each input; used on the XGBoost challenger to cross-check the EBM.",
            "Partial dependence": "Average predicted risk as one input is varied, with everything else kept at its real values.",
            "Conformal prediction": "Returns a set of plausible outcomes with a guaranteed average coverage (e.g. 90%). If the set is {stay, churn}, the model is uncertain, so route to human review.",
            "Model agreement band": "The range of probabilities given by the four statistically tied models. A wide band means equally good models disagree.",
            "Counterfactual": "The smallest realistic change to actionable inputs after which the model would predict lower risk. Not a causal guarantee.",
            "Simpson's paradox": "A pattern that reverses when the data is split into groups: zero balance looks protective overall but is riskier within the same country and product count.",
            "PSI": "Population Stability Index: how far a distribution has shifted. Below 0.10 stable, 0.10–0.25 investigate, above 0.25 significant.",
            "Sealed test set": "1,500 customers kept untouched until the end and evaluated once, so the reported performance is unbiased.",
            "Tornado chart": "Shows how much the result moves when each assumption swings from low to high, one at a time.",
            "Monte Carlo": "Repeating the campaign calculation many times with assumptions drawn at random from their ranges, to see the spread of outcomes.",
        }
        shown_terms = 0
        for term, d in GLOSSARY.items():
            if q.lower() in (term + " " + d).lower():
                shown_terms += 1
                html(f'<div class="qa"><div class="q">{term}</div><div class="a">{d}</div></div>')
        if shown_terms == 0:
            st.info("No glossary term matches that search. Try a shorter word, e.g. 'recall' or 'conformal'.")
    with g4:
        cmp_ = {r["model"]: r for r in R["03_modeling"]["comparison"]}
        zor = R["01_eda"]["zero_balance_odds_ratios"]
        ga = R["04_explainability"]["gender_ablation"]
        QA = [
            ("Why didn't you just use accuracy?",
             f"Only 20.4% of customers leave, so predicting that nobody leaves is already about 80% accurate. I report accuracy "
             f"({tm['accuracy']:.1%}) because the brief asks for it, but I selected models on ranking (ROC-AUC, PR-AUC), "
             f"probability quality (Brier) and expected campaign profit."),
            ("Why an EBM instead of XGBoost?",
             f"On validation the EBM scored ROC-AUC {cmp_['ebm']['roc_auc']:.3f} and XGBoost {cmp_['xgboost']['roc_auc']:.3f}; the paired-bootstrap "
             f"interval of the difference includes zero, so they are statistically tied. The EBM had the best Brier score and profit index, "
             f"and its explanations are exact, which matters in a regulated setting. No accuracy was given up for interpretability."),
            ("How do you know the result isn't overfitted?",
             f"I split the data before exploring it, tuned with 5-fold CV inside the 6,000 training rows, selected on a separate validation "
             f"batch, and evaluated the sealed test set once: ROC-AUC {ci['roc_auc'][0]:.3f} (95% CI {ci['roc_auc'][1]:.3f}–{ci['roc_auc'][2]:.3f}). "
             f"A fourth untouched batch gave {R['05_monitoring']['performance']['monitoring (Batch 3)']['roc_auc']:.3f}."),
            ("What is the most interesting finding?",
             f"A Simpson's paradox: zero-balance customers look safer (odds ratio {zor['raw']['odds_ratio']:.2f}), but Germany has no "
             f"zero-balance customers and most of them hold two products. Holding country and products fixed, the odds ratio becomes "
             f"{zor['+ country + products']['odds_ratio']:.2f}. Raw dashboards can point the wrong way."),
            ("Is the model fair?",
             f"Recall is essentially equal for women and men, but women get more false alarms because more of them actually leave. "
             f"Removing gender narrows the false-alarm gap ({ga['with Gender']['fpr_gap']:.3f} → {ga['without Gender']['fpr_gap']:.3f}) but "
             f"worsens calibration by gender ({ga['with Gender']['calibration_gap']:.3f} → {ga['without Gender']['calibration_gap']:.3f}). "
             f"No single metric proves fairness; I made the trade-off visible as a policy choice."),
            ("How reliable is a single score?",
             f"Each score comes with a 90% conformal set and the spread across four equally good models. On validation, customers flagged "
             f"for review were misclassified {rel['validation_flag_check']['error_rate_flagged']:.0%} of the time versus "
             f"{rel['validation_flag_check']['error_rate_not_flagged']:.0%} for the rest, so the flag points humans where the model is weakest."),
            ("What can't this model tell you?",
             "It is one 2025 snapshot: no time-to-churn, no causal effect of any intervention, and no real customer values or costs. "
             "High risk is not the same as savable; that needs a randomised retention experiment (uplift modelling)."),
        ]
        for q_, a_ in QA:
            html(f'<div class="qa"><div class="q">❓ {q_}</div><div class="a">{a_}</div></div>')

st.divider()
st.caption(DISCLAIMER + " Code, notebooks, research paper and executive summary are in the project repository.")
