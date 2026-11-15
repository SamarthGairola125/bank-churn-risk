# Decision Log

| # | Decision | Rationale | Evidence / where |
|---|---|---|---|
| D1 | Drop `Year`, `CustomerId`, `Surname` | `Year` is constant (2025); IDs carry no generalisable signal; Surname is a potential ethnicity proxy | 01_eda §1 |
| D2 | Four-way split 6,000 / 1,500 / 1,500 / 1,000, seed 42 | Keeps ~1,200 churners for training while preserving a sealed test set and a monitoring batch | `src/split.py`, `tests` |
| D3 | Stratify on Exited × Geography × Gender | Equal churn and subgroup mix in every pile; required for a reliable fairness and regional audit | 01_eda §2 |
| D4 | Split **before** pattern exploration; EDA hypotheses on train only | Prevents test-set information from shaping hypotheses and features (data snooping) | 01_eda protocol |
| D5 | Pre-register hypotheses H1–H10 | Avoids presenting post-hoc patterns as confirmed findings | `hypothesis_register.md` |
| D6 | Keep only `ThreePlusProducts` and `InactiveAge` as engineered features | Only features with > 0.002 CV-AUC gain for at least one model family; brief's four features showed none | 02 §1 |
| D7 | Train on the natural class distribution (no class weights / SMOTE) | Rebalancing left AUC unchanged but inflated mean predicted churn from 0.20 to 0.35–0.40 | 02 §2 |
| D8 | Tune on cross-validated log-loss | Rewards ranking *and* honest probabilities | 03 §1 |
| D9 | Selection rule fixed before tuned comparison | Prevents choosing the metric that flatters a favourite model | 03 header |
| D10 | Choose the EBM, no post-hoc calibration | Statistically tied on AUC; best EMP and Brier; glass-box; calibration gain below pre-set margin | 03 §4 |
| D11 | Operating threshold 0.295 (max F1 on Batch 1) | Balanced default; precision-floor and profit-optimal alternatives reported and adjustable in the app | 03 §5 |
| D12 | Mondrian split conformal (90%, by country) calibrated on Batch 1 | Distribution-free reliability flag with per-country coverage | 03 §6 |
| D13 | Evaluate Batch 2 exactly once | Unbiased final estimate | 03 §7 |
| D14 | Keep Gender as an input, document the with/without trade-off | Removing it narrows FPR gap but worsens calibration; decision belongs to compliance | 04 §6 |
| D15 | k = 4 personas | Best silhouette among fully seed-stable solutions | 04 §7 |
| D16 | All economics are user-set assumptions | None exist in the data | `src/decision.py`, app |
| D17 | Monitor with PSI **and** statistical tests | PSI missed an injected engagement drop | 05 §3 |
| D18 | Survival analysis rejected | No exit dates or censoring; tenure measured at snapshot, so hazards not identifiable | paper §10 |
| D19 | Uplift modelling not built | No treatment/control data; presented as future work with an experiment design | paper §11 |
| D20 | Counterfactuals restricted to realistic directions (activate, add product, add card, grow balance) | A model-optimal search suggested "empty the account" / "remove the card"; plausible actions only | `src/counterfactual.py`, tests |
| D21 | Tornado + Monte Carlo use the same campaign formula as the app (tested equal) | One source of truth for campaign maths | `src/decision.py`, `test_campaign_result_matches_app_formula` |
| D22 | 3D web app is an extra front end; no JS re-implementation of the model | Prevents front ends drifting apart; static mode from precomputed real outputs, live mode via API | `docs/3d-web-app.md` |
| D23 | Two scenes only: Record Galaxy + Risk Terrain | Both reveal real structure and have exact 2D twins; others deferred | `web/src/three/` |
| D24 | PCA (not UMAP) for the galaxy layout, fitted on training only | Deterministic, explainable; UMAP distances can mislead | `scripts/build_web_artifacts.py` |
| D25 | Reliability layer (multi-level conformal + model-agreement band) fitted on validation only; test numbers reporting-only | Uncertainty without touching the sealed test | `src/reliability.py`, `models/reliability_v1.json` |
| D26 | Scenes 3 and 4: Archetype Constellations (a layout of the galaxy) and Model Ensemble Orbit | Constellations reuse validated personas; Orbit makes model disagreement visible, which the four-way accuracy tie hides. Both have exact 2D twins | `web/src/three/layouts.ts`, `OrbitScene.tsx` |
| D27 | Shareable state lives in the URL query string, view settings only | Links reproduce a view for reviewers without storing anything about a person | `web/src/lib/store.tsx` |
| D28 | Large JSON and 3D load only near their sections; hero 3D starts after idle | First audit: Performance 32/13 because off-screen scenes rendered; fixed and re-measured | `docs/2026-11-15-performance-and-accessibility-audit.md` |
| D29 | API hosted from the user's own Render or Hugging Face account; CORS limited to the user's sites | No credentials in the repo; static site stays fully usable when the API sleeps | `render.yaml`, `docs/2026-11-15-api-hosting.md` |
