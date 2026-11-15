"""Local explanations for the production model.

The production model is an Explainable Boosting Machine (EBM): log-odds = intercept + sum of
per-term contributions. Those contributions are exact (not approximations), so the waterfall
shown in the app is the model's real arithmetic. For tree-ensemble challengers, SHAP is used.
"""
import numpy as np
import pandas as pd

FRIENDLY = {
    "Geography_Germany": "Country: Germany", "Geography_Spain": "Country: Spain",
    "Gender_Male": "Gender: Male", "CreditScore": "Credit score", "Age": "Age",
    "Tenure": "Tenure (years)", "Balance": "Balance", "NumOfProducts": "Number of products",
    "HasCrCard": "Has credit card", "IsActiveMember": "Active member",
    "EstimatedSalary": "Estimated salary", "ThreePlusProducts": "3+ products flag",
    "InactiveAge": "Age if inactive (age x inactivity)",
}


def friendly(term: str) -> str:
    return " × ".join(FRIENDLY.get(t.strip(), t.strip()) for t in term.split("&"))


def _final_estimator(pipe):
    return pipe.steps[-1][1] if hasattr(pipe, "steps") else pipe


def local_contributions(pipe, X: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Return (contributions in log-odds, one column per model term; intercept)."""
    model = _final_estimator(pipe)
    Xt = pipe[:-1].transform(X)
    if hasattr(model, "eval_terms"):                       # EBM: exact additive terms
        contrib = pd.DataFrame(model.eval_terms(Xt), columns=[friendly(t) for t in model.term_names_],
                               index=X.index)
        return contrib, float(np.ravel(model.intercept_)[0])
    import shap                                            # tree models: TreeSHAP
    explainer = shap.TreeExplainer(model)
    sv = explainer.shap_values(Xt)
    sv = sv[1] if isinstance(sv, list) else sv
    contrib = pd.DataFrame(sv, columns=[friendly(c) for c in Xt.columns], index=X.index)
    base = explainer.expected_value
    return contrib, float(np.ravel(base)[-1])


def _personalise(label: str, raw: pd.Series) -> str:
    """Show the customer's own value for one-hot terms (e.g. 'Gender (Female)' not 'Gender: Male')."""
    g, geo = raw.get("Gender"), raw.get("Geography")
    label = label.replace("Gender: Male", f"Gender ({g})")
    label = label.replace("Country: Germany", f"Country ({geo})" if geo == "Germany" else f"Country: not Germany ({geo})")
    label = label.replace("Country: Spain", f"Country ({geo})" if geo == "Spain" else f"Country: not Spain ({geo})")
    return label


def explain_one(pipe, row: pd.DataFrame, top: int = 6) -> pd.DataFrame:
    contrib, intercept = local_contributions(pipe, row)
    raw = row.iloc[0]
    contrib.columns = [_personalise(c, raw) for c in contrib.columns]
    contrib = contrib.T.groupby(level=0).sum().T          # merge any duplicate labels
    s = contrib.iloc[0].sort_values(key=np.abs, ascending=False)
    out = s.head(top).rename("log_odds").to_frame()
    out["direction"] = np.where(out.log_odds > 0, "raises risk", "lowers risk")
    out.attrs["intercept"] = intercept
    out.attrs["other"] = float(s.iloc[top:].sum())
    return out


def plain_english(row: pd.Series, expl: pd.DataFrame, prob: float) -> str:
    ups = [i for i, r in expl.iterrows() if r.log_odds > 0][:3]
    downs = [i for i, r in expl.iterrows() if r.log_odds < 0][:2]
    txt = f"Estimated churn probability: {prob:.1%}. "
    if ups:
        txt += "The biggest factors pushing risk up are " + ", ".join(ups) + ". "
    if downs:
        txt += "Factors holding risk down: " + ", ".join(downs) + ". "
    txt += ("These are the model's statistical reasons, based on patterns in historical data; "
            "they are associations, not proof of why this customer would leave.")
    return txt


def global_importance(pipe) -> pd.Series:
    model = _final_estimator(pipe)
    if hasattr(model, "term_importances"):
        return pd.Series(model.term_importances(), index=[friendly(t) for t in model.term_names_]).sort_values(ascending=False)
    raise NotImplementedError("global_importance is implemented for EBM only")
