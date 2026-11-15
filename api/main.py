"""Thin FastAPI wrapper around the single inference core (the frozen bundle + src/ modules).

Run locally:   uvicorn api.main:app --reload --port 8000
Endpoints:     GET /health · GET /version · POST /predict · POST /explain · POST /counterfactuals
No feature engineering happens here; every prediction goes through bundle["pipeline"], exactly
like the notebooks, the Streamlit app and the tests (parity test: tests/test_api.py).
"""
import hashlib
import os
import sys
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import config as C  # noqa: E402
from src.counterfactual import find_counterfactuals  # noqa: E402
from src.explain import explain_one  # noqa: E402
from src.uncertainty import MondrianConformal  # noqa: E402

BUNDLE = joblib.load(C.MODEL_DIR / "churn_bundle.joblib")
PIPE, META = BUNDLE["pipeline"], BUNDLE["meta"]
CONF = MondrianConformal(META["conformal_alpha"]); CONF.q_ = META["conformal_q"]
MODEL_SHA = hashlib.sha256((C.MODEL_DIR / "churn_bundle.joblib").read_bytes()).hexdigest()[:16]

app = FastAPI(title="Churn Risk Intelligence API", version="1.1.0",
              description="Scores retail-bank customers with the frozen EBM v1 model. Decision support only.")
origins = [o for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",") if o]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["*"])


class Customer(BaseModel):
    """One customer. Ranges are those seen in training data; values outside are rejected (422)."""
    CreditScore: int = Field(..., ge=350, le=850)
    Geography: Literal["France", "Germany", "Spain"]
    Gender: Literal["Female", "Male"]
    Age: int = Field(..., ge=18, le=92)
    Tenure: int = Field(..., ge=0, le=10)
    Balance: float = Field(..., ge=0, le=260000)
    NumOfProducts: int = Field(..., ge=1, le=4)
    HasCrCard: Literal[0, 1]
    IsActiveMember: Literal[0, 1]
    EstimatedSalary: float = Field(..., ge=0, le=200000)


def _frame(c: Customer) -> pd.DataFrame:
    return pd.DataFrame([c.model_dump()])[C.RAW_FEATURES]


def _tier(p: float) -> str:
    return next(name for lo, hi, name in META["tiers"] if lo <= p < hi)


def _prov() -> dict:
    return {"model": "EBM v1", "model_sha256_16": MODEL_SHA, "threshold": META["threshold"], "kind": "model estimate"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/version")
def version():
    return {"api": app.version, **_prov(), "trained_on": META["trained_on"]}


@app.post("/predict")
def predict(c: Customer):
    X = _frame(c)
    p = float(PIPE.predict_proba(X)[:, 1][0])
    return {"churn_probability": p, "churn_flag": int(p >= META["threshold"]), "risk_tier": _tier(p),
            "conformal_set_90": CONF.predict([p], [c.Geography])["set"].iloc[0],
            "natural_frequency": f"about {round(p * 100)} in 100 similar customers", "provenance": _prov()}


@app.post("/explain")
def explain(c: Customer, top: int = 6):
    e = explain_one(PIPE, _frame(c), top=top)
    return {"intercept_log_odds": e.attrs["intercept"], "other_log_odds": e.attrs["other"],
            "terms": [{"term": t, "log_odds": float(v)} for t, v in e.log_odds.items()],
            "note": "Describes the model's behaviour, not real-world causes.", "provenance": _prov()}


@app.post("/counterfactuals")
def counterfactuals(c: Customer):
    res = find_counterfactuals(PIPE, _frame(c), META["threshold"])
    items = [] if res.empty else [{"changes": r.changes, "p_after": r.p_after, "n_changes": int(r.n_changes)}
                                  for r in res.itertuples()]
    return {"threshold": META["threshold"], "counterfactuals": items,
            "note": "What the model would predict after realistic retention actions; not a guaranteed outcome.",
            "provenance": _prov()}
