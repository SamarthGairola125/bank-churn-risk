"""API contract and parity tests: the API must return exactly what the inference core returns."""
import json
import sys
from pathlib import Path

import joblib
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from api.main import app  # noqa: E402
from src import config as C  # noqa: E402
from src.data import load_raw  # noqa: E402
from src.split import get_frames  # noqa: E402

client = TestClient(app)


@pytest.fixture(scope="module")
def refs():
    b1 = get_frames(load_raw())["batch1_validation"]
    return b1.iloc[[0, 1, 2]]


def test_health_and_version():
    assert client.get("/health").json() == {"status": "ok"}
    v = client.get("/version").json()
    assert v["model"] == "EBM v1" and len(v["model_sha256_16"]) == 16


def test_predict_parity_with_core_and_notebook(refs):
    pipe = joblib.load(C.MODEL_DIR / "churn_bundle.joblib")["pipeline"]
    nb = __import__("pandas").read_csv(C.RESULTS_DIR / "batch1_predictions.csv", index_col=0)
    for idx, row in refs.iterrows():
        body = {k: (v.item() if hasattr(v, "item") else v) for k, v in row[C.RAW_FEATURES].to_dict().items()}
        r = client.post("/predict", json=body).json()
        core = pipe.predict_proba(refs.loc[[idx], C.RAW_FEATURES])[:, 1][0]
        assert abs(r["churn_probability"] - core) < 1e-6
        assert abs(r["churn_probability"] - nb.loc[idx, "p_ebm"]) < 1e-6


def test_validation_rejects_out_of_range(refs):
    body = {k: (v.item() if hasattr(v, "item") else v) for k, v in refs.iloc[0][C.RAW_FEATURES].to_dict().items()}
    body["Age"] = 150
    assert client.post("/predict", json=body).status_code == 422
    body["Age"] = 40; body["Geography"] = "Italy"
    assert client.post("/predict", json=body).status_code == 422


def test_explain_and_counterfactuals(refs):
    body = {k: (v.item() if hasattr(v, "item") else v) for k, v in refs.iloc[1][C.RAW_FEATURES].to_dict().items()}
    e = client.post("/explain", json=body).json()
    assert len(e["terms"]) == 6 and "not real-world causes" in e["note"]
    cf = client.post("/counterfactuals", json=body).json()
    assert all(x["p_after"] < cf["threshold"] for x in cf["counterfactuals"])


def test_web_artifacts_match_core():
    """Spot-check: galaxy probabilities and terrain cells equal live model predictions."""
    import pandas as pd
    pipe = joblib.load(C.MODEL_DIR / "churn_bundle.joblib")["pipeline"]
    terr = json.loads((C.ROOT / "web" / "public" / "data" / "terrain.json").read_text())
    g = terr["grids"][5]
    ages, bals = terr["age"], terr["balance"]
    for bi, ai in [(0, 0), (7, 12), (len(bals) - 1, len(ages) - 1)]:
        row = {"Geography": g["geo"], "Gender": g["gender"], "IsActiveMember": g["active"], "NumOfProducts": g["products"],
               "Age": ages[ai], "Balance": float(bals[bi]), **terr["fixed_inputs"]}
        p = pipe.predict_proba(pd.DataFrame([row])[C.RAW_FEATURES])[:, 1][0]
        assert abs(g["z"][bi * len(ages) + ai] - p) < 1e-4
