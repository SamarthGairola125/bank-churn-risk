"""Build versioned JSON artifacts for the 3D web app from the FROZEN model and saved results.

Run from the repo root:   python -m scripts.build_web_artifacts
Writes to web/public/data/:
  summary.json  headline metrics, findings, model comparison, fairness, reliability, monitoring
  galaxy.json   the 4,000 held-out customers (never the training rows): 3D PCA position, model
                probability, tier, persona, actual outcome, top drivers. No names or CustomerIds.
  terrain.json  model probability on an Age x Balance grid for chosen customer profiles
                (other inputs held at training medians). Every cell is a real model prediction.

Nothing is fitted on the sealed test set. PCA is fitted on the training partition only.
Every file starts with a header (model and split hashes, timestamp, partition, script version).
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import config as C  # noqa: E402
from src.data import load_raw  # noqa: E402
from src.explain import local_contributions  # noqa: E402
from src.split import get_frames  # noqa: E402

OUT = ROOT / "web" / "public" / "data"
SCRIPT_VERSION = "build_web_artifacts v1.0"
AGE_GRID = list(range(18, 93, 2))
MODEL_ORDER = ["ebm", "hist_gradient_boosting", "xgboost", "random_forest", "logistic_regression", "decision_tree"]
MODEL_LABELS = ["EBM (chosen)", "Gradient boosting", "XGBoost", "Random forest", "Logistic regression", "Decision tree"]
BAL_GRID = list(range(0, 250001, 10000))


def sha16(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def header(partition):
    return {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "model": "EBM v1", "model_sha256_16": sha16(C.MODEL_DIR / "churn_bundle.joblib"),
            "split_sha256_16": sha16(C.SPLIT_DIR / "split_indices.json"), "partition": partition,
            "script": SCRIPT_VERSION}


def tier_of(p, tiers):
    for lo, hi, name in tiers:
        if lo <= p < hi:
            return name
    return tiers[-1][2]


def pca_inputs(d):
    return pd.DataFrame({"Age": d.Age, "logBalance": np.log1p(d.Balance), "Products": d.NumOfProducts,
                         "Active": d.IsActiveMember, "CreditScore": d.CreditScore, "Tenure": d.Tenure,
                         "Germany": (d.Geography == "Germany").astype(int), "Spain": (d.Geography == "Spain").astype(int),
                         "Female": (d.Gender == "Female").astype(int), "HasCrCard": d.HasCrCard,
                         "Salary": d.EstimatedSalary})


def describe_term(term, r):
    t = term.split(" × ")
    if len(t) > 1:
        return "Combination: " + " + ".join(describe_term(x, r) for x in t)
    if term.startswith("Age if inactive"):
        return f"Inactive at age {int(r.Age)}" if r.IsActiveMember == 0 else "Active member (age effect softened)"
    if term == "Age":
        return f"Age {int(r.Age)}"
    if term in ("Number of products", "3+ products flag"):
        return f"Holds {int(r.NumOfProducts)} product{'s' if r.NumOfProducts > 1 else ''}"
    if term == "Active member":
        return "Active member" if r.IsActiveMember else "Not an active member"
    if term.startswith("Country"):
        return f"Based in {r.Geography}"
    if term.startswith("Gender"):
        return f"Gender: {r.Gender}"
    if term == "Balance":
        return f"Balance €{r.Balance:,.0f}"
    if term == "Credit score":
        return f"Credit score {int(r.CreditScore)}"
    if term == "Estimated salary":
        return f"Salary €{r.EstimatedSalary:,.0f}"
    if term.startswith("Tenure"):
        return f"{int(r.Tenure)} years with the bank"
    if term == "Has credit card":
        return "Has a credit card" if r.HasCrCard else "No credit card"
    return term


def build_galaxy(df, F, bundle, personas):
    pipe, meta = bundle["pipeline"], bundle["meta"]
    train = F["train"]
    held = pd.concat([F["batch1_validation"].assign(partition="validation"), F["batch2_test"].assign(partition="test"),
                      F["batch3_monitoring"].assign(partition="monitoring")])
    scaler = StandardScaler().fit(pca_inputs(train))
    pca = PCA(n_components=3, random_state=C.SEED).fit(scaler.transform(pca_inputs(train)))
    xyz = pca.transform(scaler.transform(pca_inputs(held)))
    xyz = xyz / np.abs(xyz).max(axis=0) * 10                       # scale each axis to [-10, 10] for the scene
    p = pipe.predict_proba(held[C.RAW_FEATURES])[:, 1]
    contrib, _ = local_contributions(pipe, held[C.RAW_FEATURES])
    # every model's probability, for the Ensemble Orbit scene (all fitted on training only)
    model_p = {"ebm": p, **{n: m.predict_proba(held[C.RAW_FEATURES])[:, 1] for n, m in bundle["challengers"].items()}}
    hi = p >= meta["threshold"]
    names = np.array(["Below risk threshold"] * len(held), dtype=object)
    if hi.any():
        pf = pd.DataFrame({"Age": held.Age, "logBalance": np.log1p(held.Balance), "Products": held.NumOfProducts,
                           "Active": held.IsActiveMember, "Germany": (held.Geography == "Germany").astype(int),
                           "Female": (held.Gender == "Female").astype(int), "Tenure": held.Tenure})[hi]
        lab = personas["kmeans"].predict(personas["scaler"].transform(pf))
        names[hi] = [personas["names"][int(k)]["persona"] for k in lab]
    points = []
    for i, (idx, r) in enumerate(held.iterrows()):
        c = contrib.loc[idx].sort_values(key=np.abs, ascending=False).head(4)
        points.append({"k": i, "x": round(float(xyz[i, 0]), 3), "y": round(float(xyz[i, 1]), 3), "z": round(float(xyz[i, 2]), 3),
                       "p": round(float(p[i]), 4), "tier": tier_of(p[i], meta["tiers"]), "persona": names[i],
                       "exited": int(r.Exited), "part": r.partition, "age": int(r.Age), "geo": r.Geography,
                       "gender": r.Gender, "products": int(r.NumOfProducts), "active": int(r.IsActiveMember),
                       "balance": round(float(r.Balance)), "tenure": int(r.Tenure), "credit": int(r.CreditScore),
                       "drivers": [{"text": describe_term(t, r), "v": round(float(v), 3)} for t, v in c.items()],
                       "m": [round(float(model_p[n][i]), 3) for n in MODEL_ORDER]})
    loadings = pd.DataFrame(pca.components_.T, index=pca_inputs(train).columns, columns=["PC1", "PC2", "PC3"])
    axes = []
    for pc in loadings.columns:
        top = loadings[pc].abs().sort_values(ascending=False).head(3).index
        axes.append({"axis": pc, "explained_variance": round(float(pca.explained_variance_ratio_[loadings.columns.get_loc(pc)]), 3),
                     "top_inputs": [f"{t} ({loadings.loc[t, pc]:+.2f})" for t in top]})
    return {"models": MODEL_ORDER, "model_labels": MODEL_LABELS, "tied_models": ["ebm", "hist_gradient_boosting", "xgboost", "random_forest"],
            "header": header("held-out customers only: validation 1,500 + test 1,500 + monitoring 1,000; PCA fitted on training 6,000"),
            "note": "Positions come from PCA of 11 standardized inputs. Nearby points have similar profiles; distance is a summary, not a risk measure.",
            "threshold": meta["threshold"], "tiers": meta["tiers"], "axes": axes, "points": points}


def build_terrain(F, bundle):
    pipe = bundle["pipeline"]
    tr = F["train"]
    med = {"CreditScore": int(tr.CreditScore.median()), "Tenure": int(tr.Tenure.median()),
           "EstimatedSalary": float(round(tr.EstimatedSalary.median())), "HasCrCard": 1}
    grids = []
    for geo in C.GEOGRAPHIES:
        for gender in C.GENDERS:
            for active in (0, 1):
                for products in (1, 2, 3):
                    rows = [{"Geography": geo, "Gender": gender, "IsActiveMember": active, "NumOfProducts": products,
                             "Age": a, "Balance": float(b), **med} for b in BAL_GRID for a in AGE_GRID]
                    p = pipe.predict_proba(pd.DataFrame(rows)[C.RAW_FEATURES])[:, 1]
                    grids.append({"geo": geo, "gender": gender, "active": active, "products": products,
                                  "z": [round(float(v), 4) for v in p]})        # row-major: balance outer, age inner
    return {"header": header("model predictions on a synthetic input grid (no real customers)"),
            "note": "Each cell is the frozen model's prediction for a profile with that age and balance; other inputs at training medians.",
            "fixed_inputs": med, "age": AGE_GRID, "balance": BAL_GRID, "threshold": bundle["meta"]["threshold"], "grids": grids}


def build_summary(bundle):
    R = {f.stem: json.loads(f.read_text()) for f in C.RESULTS_DIR.glob("*.json")}
    meta = bundle["meta"]
    seg = R["01_eda"]["segments"]
    return {"header": header("see each block"), "threshold": meta["threshold"], "tiers": meta["tiers"],
            "dataset": {"customers": 10000, "churn_rate": R["01_eda"]["quality"]["churn_rate"], "countries": ["France", "Germany", "Spain"]},
            "test": {"partition": "sealed test, 1,500 customers, evaluated once", "metrics": meta["test_metrics"], "ci": meta["test_ci"],
                     "confusion": R["03_modeling"]["test_confusion"], "gains": R["03_modeling"]["test_gains"],
                     "coverage": meta["test_coverage"]},
            "segments": {k: v for k, v in seg.items()}, "age_activity": R["01_eda"]["age_activity"],
            "zero_balance": {"by_country": R["01_eda"]["zero_balance_by_country"], "odds_ratios": R["01_eda"]["zero_balance_odds_ratios"]},
            "hypotheses": R["01_eda"]["hypotheses"],
            "ablation": [a for a in R["02_features"]["ablation"] if a["config"].startswith("+ ")],
            "comparison": R["03_modeling"]["comparison"], "importance": R["04_explainability"]["importance_shares"],
            "rank_agreement": R["04_explainability"]["rank_agreement"], "pdp": R["04_explainability"]["pdp"],
            "fairness": R["04_explainability"]["fairness_test"], "gender_ablation": R["04_explainability"]["gender_ablation"],
            "subgroup_intervals": R.get("07_subgroup_intervals"), "reliability": R.get("06_reliability"),
            "personas": R["04_explainability"]["personas"], "monitoring": R["05_monitoring"],
            "budget_scenarios": R["04_explainability"]["budget_scenarios"]}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = load_raw()
    F = get_frames(df)
    bundle = joblib.load(C.MODEL_DIR / "churn_bundle.joblib")
    personas = joblib.load(C.MODEL_DIR / "personas.joblib")
    for name, obj in [("summary", build_summary(bundle)), ("galaxy", build_galaxy(df, F, bundle, personas)),
                      ("terrain", build_terrain(F, bundle))]:
        path = OUT / f"{name}.json"
        path.write_text(json.dumps(obj, separators=(",", ":"), default=float))
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
