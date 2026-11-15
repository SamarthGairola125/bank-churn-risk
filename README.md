# Churn Risk Intelligence: Predictive Modelling and Risk Scoring for Bank Customer Churn

**Live app:** `https://<your-app>.streamlit.app` · **3D web experience:** `https://<your-site>` · **Research paper:** [`reports/research_paper.pdf`](reports/research_paper.pdf) · **Executive summary:** [`reports/executive_summary.pdf`](reports/executive_summary.pdf)

A churn risk-scoring and retention decision-support system for 10,000 European retail-bank customers (France, Germany, Spain; 2025 snapshot; 20.4% churn). Built for the Unified Mentor data science internship (client brief: European Central Bank).

## Results at a glance (sealed test set, evaluated once)

| Metric | Value (95% bootstrap CI) |
|---|---|
| ROC-AUC | **0.870** (0.848–0.891) |
| PR-AUC | 0.700 (0.652–0.749) |
| Recall / Precision at threshold 0.295 | 0.63 / 0.61 |
| Lift in top 10% | 4.05× (reaches 41% of churners) |
| Calibration error (ECE) | 0.015 |
| Conformal coverage (target 90%) | 89.7%, holds in every country |

**Production model:** an Explainable Boosting Machine (glass-box). It is statistically tied with gradient boosting and XGBoost on accuracy, and has the best expected profit, the best Brier score and exact explanations.

## What makes this different from a standard churn notebook

1. **Simpson's paradox found and explained.** Zero-balance customers look *safer* in raw data (OR 0.51), but are *riskier* once country and product count are held fixed (OR 1.40, CI 1.17–1.69). Germany has no zero-balance customers at all.
2. **Prescribed features tested, not assumed.** All four engineered features from the brief fail an ablation test. Two features derived from the EDA lift logistic regression from AUC 0.772 to 0.840.
3. **No test-set snooping.** The four-way stratified split (6,000 / 1,500 / 1,500 / 1,000, stratified on churn × country × gender) is made before exploration; hypotheses are tested on training data only; the test set is used once.
4. **Model selection rule declared in advance:** statistical equivalence → expected maximum profit → Brier score → interpretability.
5. **Probabilities you can trust.** Rebalancing (class weights / SMOTE) is shown to distort probabilities, so the model trains on the natural mix and uses an explicit threshold.
6. **Reliability layer.** Mondrian conformal prediction flags "uncertain" customers, who are misclassified 50% of the time vs 12% otherwise, for human review.
7. **Fairness trade-off measured.** Removing Gender narrows the false-positive gap (0.052 → 0.019) but worsens calibration by gender (0.006 → 0.030).
8. **Decision intelligence.** Risk personas, budget-constrained campaign optimisation, and sensitivity of profit to the (assumed) economics.
9. **Monitoring that is actually tested.** Injected drift scenarios show PSI catches 3 of 4 shifts but misses a 25% engagement drop that a statistical test catches.

## 🌐 3D web experience (v1.1, additional showcase)

A React + Three.js site in `web/` that tells the project's story and lets you explore it in 3D, using the **same frozen model** (no prediction logic in JavaScript):

- **Record Galaxy → Archetype Constellations:** the 4,000 held-out customers in 3D (PCA layout), coloured by predicted risk, persona or actual outcome. One click regroups them into the four high-risk personas (animated), each labelled with size, predicted and observed churn. Click any point for its exact explanation.
- **Model Ensemble Orbit:** the selected customer's score from all six trained models, orbiting at the height of each prediction around the threshold ring; shows how many models agree and how far the four statistically tied models disagree.
- **Risk Terrain:** the model's predicted churn over age × balance for a chosen profile, with a movable threshold plane.
- **Story:** six findings as annotated infographics (Simpson's paradox included). **Trust:** brief metrics with CIs, fairness intervals, reliability, monitoring and limitations.
- **Usability:** dark/light theme (remembers your choice, follows the system), command palette (`Ctrl/⌘ K`), presentation mode (`P`, arrow keys, `Esc`) for the video, and **shareable links** — the selected customer, layout, colouring and terrain settings live in the URL.
- Every 3D view has an exact **2D mode**, a reduced-motion setting and a WebGL fallback. Live scoring runs through `api/` (FastAPI) when configured; otherwise it links to the Streamlit app.
- **Measured:** Lighthouse 100/100/100/100 on desktop and 90/100/100/100 on simulated mobile; axe-core: 0 WCAG A/AA violations in light, dark, 2D, palette and mobile states. Frame rates were measured only with software WebGL (no GPU) — see [`docs/2026-11-15-performance-and-accessibility-audit.md`](docs/2026-11-15-performance-and-accessibility-audit.md).
- **Hosting the API:** `render.yaml` (Render Blueprint) and Hugging Face Spaces steps in [`docs/2026-11-15-api-hosting.md`](docs/2026-11-15-api-hosting.md).

```bash
python -m scripts.build_web_artifacts && cd web && npm install && npm run build   # static site in web/dist
uvicorn api.main:app --port 8000                                                  # optional live-scoring API
```
Details: [`docs/3d-web-app.md`](docs/3d-web-app.md).

## What's new in v1.1 (Streamlit)
- **Counterfactual finder** (What-If): the smallest *realistic* change that would clear the churn flag.
- **Tornado + Monte Carlo** (Campaign): which assumption matters most, and the chance a campaign loses money.
- **Governance & Learn** tab: model card, decision log, searchable glossary, interview-prep answers built from real results.
- **Honesty badges** (Observed / Model estimate / Assumption / Simulated), provenance chips, a reliability layer and subgroup confidence intervals.

## The app (11 tabs)

Tabs 1–4 are the **four core modules required by the brief**; tabs 5–9 are extensions.

| Tab | Brief module? | What it shows |
|---|---|---|
| 🏠 Home | — | Infographic overview: headline results, how it works, the four big churn signals, risk tiers, brief checklist |
| 🧮 Risk Calculator | ✅ Customer churn risk calculator | Enter features → probability, risk tier, churn flag, "x in 10 similar customers leave" icons, reliability check, plain-language drivers, persona and next step |
| 📊 Distribution | ✅ Probability distribution visualization | Histogram by tier, tier donut, risk by country / products / activity / age / gender, concentration curve |
| 🔑 Feature Importance | ✅ Feature importance dashboard | Importance ranking, partial dependence (age, products, activity, any numeric input), SHAP summary, cross-model agreement |
| 🔄 What-If | ✅ What-if scenario simulator | Adjust engagement and product levers → before/after risk with icons; sensitivity curves |
| 🎯 Campaign | Extension | Budget-limited targeting under explicit assumptions; downloadable list |
| 📁 Batch Scoring | Extension | Upload a CSV → validated, ranked scores with flag, tier, reliability, persona |
| ⚖️ Model & Fairness | Extension (+ brief metrics) | Accuracy, Precision, Recall, F1, ROC-AUC with CIs; model comparison; threshold explorer; calibration; fairness audit |
| 📡 Monitoring | Extension | Monitoring batch, drift (PSI), injected drift scenarios, drift check on uploads |
| 🔬 Research | Extension | Hypothesis verdicts, Simpson's paradox, feature ablation, all figures |
| 🏛️ Governance & Learn | Extension | Model card, decision log, glossary, interview prep |

## Brief compliance

| Brief requirement | Where it is satisfied |
|---|---|
| Handle missing values | None present (verified): `notebooks/01_eda.ipynb` §1, `src/data.py` validation |
| Remove CustomerId, Surname | `src/features.py` (`FeatureEngineer` keeps model inputs only); constant `Year` also dropped |
| One-hot encode Geography, Gender | `src/pipeline.py` (`OneHotEncoder`) |
| Scale numeric features where required | `StandardScaler` for logistic regression (tree models need none) |
| Balance-to-salary, product density, engagement-product, age-tenure features | Implemented in `src/features.py`; evaluated by ablation in notebook 02 (no gain, so not in final model); shown per customer in the app |
| Stratified train-test split, preserve churn distribution, k-fold CV | 4-way stratified split (`src/split.py`) + 5-fold stratified CV (notebooks 02–03) |
| Logistic regression, decision tree, random forest, gradient boosting, XGBoost | All tuned and compared in notebook 03 (+ EBM) |
| Accuracy, Precision, Recall, F1, ROC-AUC | Notebook 03 §7; app ⚖️ Model & Fairness; paper Table 4 |
| Feature importance ranking, SHAP, partial dependence | Notebook 04; app 🔑 Feature Importance |
| Target Exited; output churn probability + threshold-based flag | Every score in the app and batch output (`churn_probability`, `churn_flag`) |
| Streamlit: risk calculator, probability distribution, feature importance dashboard, what-if simulator | App tabs 2–5 |
| Users input features, adjust engagement/product values, observe probability changes | 🧮 Risk Calculator and 🔄 What-If |
| Deliverable: research paper (EDA, insights, recommendations) | `reports/research_paper.pdf` |
| Deliverable: Streamlit dashboard | `app/streamlit_app.py` (deployed link above) |
| Deliverable: executive summary for government stakeholders | `reports/executive_summary.pdf` |

## Repository structure

```
bank-churn-risk/
├── app/streamlit_app.py            # the decision-support app
├── app/ui.py                       # infographic UI components (cards, icons, flows)
├── api/                            # FastAPI live-scoring service (+ Dockerfile)
├── render.yaml                     # one-click Render deployment of the API (your account)
├── scripts/                        # build_web_artifacts.py, build_reliability.py, audit_axe.py, audit_fps.py
├── web/                            # 3D web app (React + Vite + React Three Fiber)
├── data/raw/European_Bank.csv      # dataset as provided
├── data/splits/split_indices.json  # the fixed four-way split (seed 42)
├── docs/                           # decision log, hypothesis register, model card, API hosting, audits (Lighthouse/axe/fps)
├── models/churn_bundle.joblib      # single production pipeline (features + preprocessing + EBM) + metadata
├── models/personas.joblib          # persona clustering model
├── notebooks/
│   ├── 01_eda.ipynb                              # data quality, EDA, hypothesis tests, Simpson's paradox
│   ├── 02_feature_engineering.ipynb              # ablation, imbalance strategies, logistic baseline
│   ├── 03_modeling.ipynb                         # 6 models, calibration, thresholds, conformal, sealed test
│   ├── 04_explainability_fairness_decisions.ipynb# EBM + SHAP, PDP/ICE, fairness, personas, budget optimisation
│   └── 05_monitoring.ipynb                       # Batch 3 monitoring and drift scenarios
├── reports/                        # research paper, executive summary (PDF + DOCX + Markdown source), figures, results JSON
├── src/                            # shared library used by notebooks, app and tests
│   ├── config.py  data.py  split.py  features.py  pipeline.py
│   ├── evaluate.py  decision.py  uncertainty.py  fairness.py  monitoring.py  explain.py
└── tests/                          # 22 automated tests (core, decision maths, API parity, web artifacts)
```

The app and notebooks share **one** pipeline object, so feature logic cannot diverge. A test checks that the saved model reproduces the reported test AUC exactly.

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt                        # Python 3.13
streamlit run app/streamlit_app.py
pytest -q                                              # 22 tests
```

To re-run the analysis, execute the notebooks in order (01 → 05). `python -m src.split` regenerates the split, and a test confirms it is identical to the saved one.

## Limitations

Single cross-sectional snapshot (no time-to-churn; Batch 3 is not a future period) · observational associations, not causes · unknown timing of `IsActiveMember` / `NumOfProducts` relative to exit · no real customer-value or cost data (all economics are labelled assumptions) · small 3–4-product and 61+ groups · `EstimatedSalary` appears synthetic · the dataset is a public benchmark, so results need validation on a real portfolio · individual-bank churn evidence is not a measure of euro-area deposit flight.

## Tech stack

Python 3.13 · pandas · scikit-learn · InterpretML (EBM) · XGBoost · SHAP · statsmodels · SciPy · Plotly · Streamlit · pytest
