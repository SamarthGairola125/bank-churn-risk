"""Reliability layer (F2): multi-level conformal sets and a model-agreement band.

Wraps the frozen production model; never modifies it.

* Conformal sets at 80/90/95% coverage, Mondrian by country, fitted on the VALIDATION
  partition only. The guarantee is marginal (on average over customers), not per person.
* Agreement band: min-max range of predicted probability across the four models that were
  statistically tied on validation AUC (EBM, gradient boosting, XGBoost, random forest).
  A wide band means equally good models disagree about this customer.
"""
import hashlib
import json
from datetime import date

import numpy as np
import pandas as pd

from . import config as C
from .uncertainty import conformal_quantile

LEVELS = (0.80, 0.90, 0.95)
TIED_MODELS = ("hist_gradient_boosting", "xgboost", "random_forest")   # + the EBM champion
ARTIFACT = C.MODEL_DIR / "reliability_v1.json"


def file_hash(path) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]


def fit_conformal_levels(y_val, p_val, groups, levels=LEVELS) -> dict:
    y_val, p_val, groups = map(np.asarray, (y_val, p_val, groups))
    out = {}
    for lv in levels:
        a = round(1 - lv, 4)
        q = {g: conformal_quantile(y_val[groups == g], p_val[groups == g], a) for g in np.unique(groups)}
        q["__all__"] = conformal_quantile(y_val, p_val, a)
        out[f"{lv:.2f}"] = q
    return out


def conformal_set(p: float, group: str, q_by_level: dict, level: float) -> str:
    q = q_by_level[f"{level:.2f}"]
    qq = q.get(group, q["__all__"])
    c1, c0 = (1 - p) <= qq, p <= qq
    return "uncertain" if (c0 and c1) else ("churn" if c1 else ("stay" if c0 else "empty"))


def agreement_band(champion, challengers: dict, X: pd.DataFrame) -> pd.DataFrame:
    probs = {"ebm": champion.predict_proba(X)[:, 1]}
    for name in TIED_MODELS:
        probs[name] = challengers[name].predict_proba(X)[:, 1]
    P = pd.DataFrame(probs, index=X.index)
    return pd.DataFrame({"p": P["ebm"], "band_low": P.min(axis=1), "band_high": P.max(axis=1),
                         "band_width": P.max(axis=1) - P.min(axis=1)}).join(P.add_prefix("p_"))


def save_artifact(q_by_level, wide_band_threshold, extra: dict):
    meta = {"artifact": "reliability_v1", "fitted_on": "batch1_validation (1,500 rows)", "fit_date": str(date.today()),
            "champion_bundle_sha256_16": file_hash(C.MODEL_DIR / "churn_bundle.joblib"),
            "split_sha256_16": file_hash(C.SPLIT_DIR / "split_indices.json"), "seed": C.SEED,
            "levels": list(LEVELS), "conformal_q": q_by_level, "wide_band_threshold": wide_band_threshold,
            "tied_models": ["ebm", *TIED_MODELS], **extra}
    ARTIFACT.write_text(json.dumps(meta, indent=2, default=float))
    return meta


def load_artifact() -> dict:
    return json.loads(ARTIFACT.read_text())


def review_flag(conf_set: str, band_width: float, wide_band_threshold: float) -> bool:
    """Human-review flag: model can't decide at 90% coverage, or equally good models disagree widely."""
    return conf_set == "uncertain" or band_width >= wide_band_threshold
