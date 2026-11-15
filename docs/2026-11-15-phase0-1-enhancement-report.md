# Phase 0 + Phase 1 Report: Enhancement Discovery (Master Enhancement Prompt 4.0)

Date: 2026-11-15 · Status: **plan only, no application code written** · Awaiting choices (see §12)

---

## 1. Access confirmation

| Item | Accessed? |
|---|---|
| Repository `bank-churn-risk/` (all folders) | Yes |
| `data/raw/European_Bank.csv` | Yes, verified |
| `context.md`, Master Prompt 2.0 | Yes (earlier in session) |
| Master Prompt 3.0 | **No**: never provided. 4.0 says it extends 2.0/3.0; only 2.0 is in force here |
| Universal 1,500-line enhancement prompt (shared with ARES) | Read; it was interrupted, and 4.0 is treated as the governing prompt. Its rules agree with 4.0 (preserve the model, ask before migrations) |
| ARES repository | **Not present.** Only the banking project is in this workspace; no cross-project data mixing is possible |
| Node.js for a web app | Available (v22) |

## 2. Project Adapter Block (verified)

```
PROJECT_NAME:               Predictive Modeling & Risk Scoring for Bank Customer Churn
PROJECT_SHORT_CODE:         bank-churn-risk
DOMAIN:                     Retail banking customer attrition
INSTITUTIONAL_CONTEXT:      Unified Mentor internship (client brief: ECB); public benchmark dataset; not an official ECB system
PRIMARY_AUDIENCE:           Internship evaluators; retention / risk analysts
SECONDARY_AUDIENCE:         Executives; interviewers / recruiters
DATASET_FILE(S):            data/raw/European_Bank.csv  (sha256 31be60acb8660d5a…)
CONTEXT_FILE(S):            context.md; Master Prompt 2.0; docs/*.md
ROW_COUNT / COLUMN_COUNT:   10,000 / 14 — VERIFIED
TARGET_VARIABLE:            Exited (1 = churned, 0 = retained)
POSITIVE_CLASS_MEANING:     Customer left the bank
BASE_RATE:                  20.37% (2,037) — VERIFIED
IDENTIFIER_COLUMNS:         CustomerId, Surname (never features); Year constant (dropped)
SENSITIVE_ATTRIBUTES:       Gender, Age, Geography
ACTIONABLE_FEATURES:        IsActiveMember, NumOfProducts, HasCrCard, Balance  (src/config.py ACTIONABLE)
CONTEXTUAL_FEATURES:        Age, Gender, Geography, Tenure, CreditScore, EstimatedSalary  (src/config.py IMMUTABLE)
DATA_PARTITION:             6,000 / 1,500 / 1,500 / 1,000, stratified Exited×Geography×Gender (sha256 7bfc9ee2b032be4c…)
RANDOM_SEED(S):             42
CHAMPION_MODEL:             Explainable Boosting Machine (InterpretML 0.7.8), uncalibrated (post-hoc calibration rejected)
CHALLENGER_MODELS:          Logistic regression, decision tree, random forest, hist. gradient boosting, XGBoost (stored in bundle)
MODEL_ARTIFACT_PATH(S):     models/churn_bundle.joblib (sha256 5f931a5d26423a11…), models/personas.joblib
PIPELINE_ENTRY_POINT:       bundle["pipeline"].predict_proba(X[C.RAW_FEATURES])  (src/pipeline.py + src/features.py)
HEADLINE_METRICS:           Sealed test: ROC-AUC 0.870 [0.848–0.891] · PR-AUC 0.700 [0.652–0.749] · Brier 0.102 · ECE 0.015
DECISION_THRESHOLD(S):      0.295 (max F1 on Batch 1); alternatives 0.37 (precision ≥ 70%), 0.20 (illustrative EMP)
EXISTING_UI:                Streamlit, 10 tabs (Appendix G of the prompt says 5: outdated)
REQUIRED_DELIVERABLES:      Research paper, Streamlit app, executive summary (+ form: GitHub, paper link, deployed link, 2 videos)
TIMELINE_REMAINING:         Submission deadline stated as TODAY (2026-11-15) — CONFLICT with a 10–15-day roadmap, see §11
HOSTING_CONSTRAINTS:        Free tier assumed (Streamlit Community Cloud); UNKNOWN for an API/web host
BRAND_DIRECTION:            Three options proposed (§9)
KNOWN_FINDINGS_TO_FEATURE:  Zero-balance Simpson's paradox; product-count regimes (n=266, 60); age×inactivity; Germany ≈2×; brief features fail ablation; PSI misses engagement drop
THINGS_THAT_MUST_NOT_CHANGE:Split indices + seed; champion bundle; sealed-test results; threshold 0.295 as default
```

## 3. Project State Report

**Repository:** `src/` (11 modules: config, data, split, features, pipeline, evaluate, decision, uncertainty, fairness, monitoring, explain) · `notebooks/` 01–05 (executed) · `models/` (bundle + personas) · `app/` (streamlit_app.py, ui.py) · `reports/` (paper PDF/DOCX/MD, summary, 23 figures, 5 results JSON) · `docs/` (decision log, hypothesis register, model card, innovation backlog) · `tests/` (14 passing).

**Environment:** Python 3.13; scikit-learn 1.9.1, interpret-core 0.7.8, xgboost 3.4.1, shap 0.54.1, streamlit 1.67.0, pandas 3.0.5, numpy 2.5.3. The bundle loads with **no warnings**.

**Deliverables:** paper ✅ (author placeholder pending) · executive summary ✅ (same) · Streamlit app ✅ (not yet deployed) · GitHub repo ⏳ (user must push) · videos ⏳ (user must record).

**Contradictions found:** (1) the prompt's Appendix G lists 5 tabs and an "uncalibrated/calibrated XGBoost" champion; the repo has 10 tabs and an EBM champion. The repo wins. (2) Master Prompt 3.0 is referenced but absent. (3) The timeline conflict in §11.

| Class | Assets |
|---|---|
| **FROZEN** | `models/churn_bundle.joblib`, `models/personas.joblib`, `data/splits/split_indices.json`, seed 42, sealed-test numbers in `reports/results/03_modeling.json`, raw CSV |
| **EXTENDABLE** | `src/*` (new modules beside existing ones), `app/*`, `reports/*` text, `docs/*`, `tests/*` |
| **REPLACEABLE (approval + new version only)** | Threshold default, persona model (would become `personas_v2`), any calibrator (`_v2`) |

## 4. Parity baseline (3 reference records from Batch 1)

| CustomerId | Notebook (`batch1_predictions.csv`) | Inference core (bundle) | Streamlit (AppTest, display) |
|---|---|---|---|
| 15643966 | 0.162557 | 0.162557 | 16% ✓ |
| 15625047 | 0.258005 | 0.258005 | 26% ✓ |
| 15736816 | 0.165138 | 0.165138 | 17% ✓ |

Max |notebook − core| = 2.8e-17. Streamlit displays whole percentages (rounding only). The existing test `test_bundle_reproduces_reported_test_auc` also checks the bundle against the reported test AUC exactly.

## 5. Capability audit (1 = weak, 5 = strong)

| Capability (exists today) | Correct | Clear | Useful | Visual | Robust | Gap |
|---|---|---|---|---|---|---|
| Single-customer scoring + flag + tier | 5 | 5 | 5 | 4 | 5 | No provenance chip; 10-icon array (100 would show more precision) |
| Exact local explanation (EBM terms) | 5 | 4 | 5 | 4 | 5 | No actionable/contextual tag on each driver |
| What-if (one lever at a time) | 5 | 4 | 4 | 4 | 5 | **No counterfactual search** ("smallest change to drop below threshold") |
| Conformal reliability + disagreement | 5 | 3 | 4 | 2 | 4 | Not visualised as a band; coverage level fixed at 90% |
| Distribution / portfolio | 5 | 4 | 4 | 4 | 5 | No low-n fading in heatmaps; no cross-filtering |
| Feature importance, SHAP, PDP | 5 | 4 | 4 | 4 | 5 | No permutation importance; no stability score |
| Campaign planner (assumptions) | 4 | 4 | 4 | 3 | 4 | No tornado/Monte Carlo; assumption badges missing |
| Fairness audit | 5 | 4 | 4 | 3 | 5 | No intervals on subgroup metrics |
| Drift monitoring | 5 | 4 | 3 | 3 | 4 | Single snapshot (disclosed); no control-chart view |
| Governance (model card, logs) | 5 | 3 | 3 | 1 | 5 | Docs exist but are not visible in the app |
| Honesty badging | 4 | 3 | — | 2 | — | **No consistent Observed / Estimated / Assumed / Simulated badges** |

## 6. Personas and their key decision

| Persona | Key decision | Needs in < 5 seconds |
|---|---|---|
| **Internship evaluator** (primary) | "Does this meet the brief, and is it outstanding?" | Brief checklist; headline test metrics with CIs; one original finding |
| **Retention manager** | "Whom do I contact this week with a fixed budget, and what do I say?" | Ranked list; why each customer is at risk; which levers are actionable; how reliable the score is |
| **Executive / interviewer** | "Can I trust this, and what does it mean for the bank?" | Plain-language story; limitations; fairness position; no over-claiming |

## 7. Proposed new features (Feature Evaluation Matrix, max 8)

| # | Feature | User → decision | Method / data | Basis | Data fit | Risk of misleading | Visual form | Effort | Verification | MoSCoW |
|---|---|---|---|---|---|---|---|---|---|---|
| F1 | **Honesty badges + provenance chips** | All → trust each number | Badge: Observed / Estimated / Assumed / Simulated; chip: model sha + partition | Established practice | Full | Low | Small coloured tags beside every metric | 2 h | Script asserts every metric card has a badge | **Must** |
| F2 | **Counterfactual finder** | Retention mgr → which lever to pull | Search over actionable features within training ranges (grid/greedy on the frozen model); immutable locked; rank by size of change | Adapted (DiCE-style, Mothilal et al. 2020) | Full | Read as a causal promise → "model would predict" label | Before/after cards; change table | 4 h | Unit test: every returned CF crosses the threshold and respects bounds | **Must** |
| F3 | **100-icon array + natural frequencies** | Exec / retention → grasp a probability | Calibrated p → "about 31 in 100 similar customers" (ECE 0.015 supports this) | **Cross-domain: healthcare risk communication** (icon arrays, natural frequencies) | Full | Low (model is calibrated) | 10×10 icon grid with uncertainty shading from conformal set | 2 h | Icons filled = round(100p) test | **Should** |
| F4 | **Tornado + Monte Carlo campaign simulator** | Finance → is the campaign worth it under uncertainty? | Vary each assumption ±; sample assumptions from user ranges; distribution of net value | **Cross-domain: weather ensembles / decision analysis** | Partial (all economics assumed) | Read as a forecast → "Assumed" badges, ranges not points | Tornado chart; outcome ridgeline / histogram | 4 h | Deterministic seed; tornado ordering test | **Should** |
| F5 | **Control-chart drift board** | Model owner → retrain or not | PSI + KS per feature as traffic-light tiles; synthetic scenarios labelled "Simulated" | **Cross-domain: industrial SPC / alarm hierarchies** | Partial (single snapshot, disclosed) | Read as real drift → "Simulated" badge | Tile board + distribution overlay | 3 h | Alarms fire on injected shift, silent on Batch 3 (existing test logic) | **Could** |
| F6 | **Explanation stability + permutation importance** | Evaluator → are explanations robust? | Perturb inputs ±small noise / bootstrap models; Spearman of top drivers; permutation importance on Batch 1 | Established | Full | Low | Stability gauge; method-comparison bars | 3 h | Stability score in [0,1]; permutation computed on validation only | **Should** |
| F7 | **3D-ready artifacts: PCA embedding + risk-terrain grid** | Evaluator / exec → see structure | PCA fit on train (3 comps), transform all; model scored on an Age × Balance grid (others at medians) | Established | Full | UMAP-style over-reading → PCA default + note | Feeds 3D scenes (§8) and a 2D contour twin | 3 h | Grid values = core predictions (parity test) | **Should** (only if web app approved) |
| F8 | **In-app Governance + Learn tab** | Evaluator / interviewer → defend decisions | Render existing model card, decision log, hypothesis register; glossary; 5 interview-prep cards from real results | Established | Full | Low | Cards + searchable tables | 2 h | Content loads from `docs/`, no hard-coded numbers | **Should** |

Backlog (not now): FastAPI + React/Three.js web app (see §10), uplift modelling (no treatment data), survival (no exit dates), TabPFN challenger, saved-scenario URLs.

## 8. Candidate 3D scenes (only if a web app is approved)

| Scene | Purpose | Data | 2D alternative | Perf. risk |
|---|---|---|---|---|
| **Record Galaxy** | Explore structure: 4,000 held-out customers as points (PCA), coloured by calibrated risk, click → explanation | F7 embedding (real) | Scatter of PC1×PC2 | Low (instanced points) |
| **Risk Terrain + Decision Plane** | Show how risk varies over Age × Balance, with the 0.295 threshold as a translucent plane that moves with a slider | F7 grid scored by the real model (Strategy C, labelled approximation) | Contour/heatmap | Low |
| **Archetype Constellations** | Galaxy regroups into the 4 personas with transitions | personas.joblib (stable, ARI = 1) | Persona cards + bar chart | Medium |
| **Model Ensemble Orbit** | 6 models as satellites around one customer → disagreement | Bundle challengers (real) | Dot strip of 6 probabilities | Low |
| Hero (decorative) | First impression; labelled "decorative" | None | Static image | Low |

No 3D bars, pies or perspective for quantities; exact values always in 2D.

## 9. Three design directions

| Direction | Mood | Palette (to be CVD-validated before use) | Type pairing | Fit |
|---|---|---|---|---|
| **A · Institutional Calm** (recommended) | Trustworthy, central-bank sober, premium | Deep navy surfaces, soft white, signal amber accent; risk scale cividis-like | Inter + IBM Plex Mono numerals | Best for an ECB-framed brief and evaluators |
| B · Quantum Lab | Scientific, dark, glowing data | Near-black, cyan/violet accents | Space Grotesk + JetBrains Mono | Strong 3D showcase; risk of "flashy" |
| C · Editorial Paper | Data-journalism, readable, printable | Warm off-white, ink black, one bold accent | Source Serif + Inter | Excellent for the paper/summary; weaker for 3D |

## 10. Technical architecture

```
src/ (single inference core: FeatureEngineer → preprocessing → EBM)  ← FROZEN bundle
   ├── src/counterfactual.py, src/stability.py … (new, beside existing)
   ├── scripts/build_web_artifacts.py → artifacts/web/*.json (versioned, with header: model sha, partition, timestamp)
   ├── api/ FastAPI (/predict /explain /whatif /counterfactuals /batch /health /version) — only if web app approved
   ├── app/ Streamlit (required deliverable, upgraded in place)
   └── web/ React + Vite + TypeScript + React Three Fiber (optional showcase)
```

**Client-side inference strategy (for the optional web app):** Strategy A (API) for scoring, what-if and counterfactuals. Strategy C (precomputed grid, labelled "approximation") for the risk terrain only. **ONNX (B) rejected for now:** EBM-to-ONNX conversion is not part of InterpretML's core and would need its own parity proof. Parity test: the same reference records must match through core, API, Streamlit and web to 1e-6 (A).

## 11. Challenged assumptions and risks

**Assumptions challenged**
1. **"3D makes it more credible."** Evaluators grade the brief: paper, Streamlit, summary. 3D adds memorability, not evidence. It is optional by design (prompt rule 16).
2. **"The 10–15-day roadmap fits."** The stated deadline is **today**. Phases 2–13 cannot be done properly today; trying would risk the required deliverables (rule 569).
3. **"More tabs = better."** Streamlit already has 10 tabs. New capabilities should go *inside* existing tabs (counterfactuals into What-If, badges everywhere) rather than adding tabs.
4. **"0.295 is the right threshold for every use."** It is a max-F1 default. A budget-limited campaign should use top-K instead, which the planner already supports.

**Risks and mitigations**
| Risk | Mitigation |
|---|---|
| Missing today's deadline by expanding scope | Submit the current verified build today; enhancements in a dated v1.1 |
| Free-tier hosting for API + web + Streamlit (cold starts, limits) | Static mode (precomputed JSON) for the web app; API optional; verify current free-tier terms before choosing |
| Front ends drifting apart in predictions | One core + parity tests across every path (baseline already passes) |
| Counterfactuals read as causal advice | "Model would predict" wording, actionable-only levers, training-range bounds |
| Honesty badges inconsistently applied | Automated check that every metric card carries a badge |

## 12. Roadmap options (choose one)

**Option 1: Submit today, polish Streamlit (≈4–5 h, recommended).** Phase 2-lite: F1 badges, F2 counterfactual finder, F3 100-icon array, F8 governance/learn tab, inside the existing Streamlit app. Tests and parity rerun; README, paper and summary unchanged except the author name. Cut first if time runs short: F8, then F3.

**Option 2: Option 1 today, then the 3D web app as a post-submission portfolio piece (10–15 days).** Phases 3–13 of the prompt: artifacts + FastAPI → design system → React/R3F shell → Galaxy + Terrain → motion → trust modules → QA → deploy. It would be linked from the README later as v2.

**Option 3: Attempt the web app today.** Not recommended: high risk to the required deliverables, and no time for the verification the prompt demands.

**Files Phase 0/1 created:** `docs/2026-11-15-phase0-1-enhancement-report.md` (this file). Nothing else was created or modified.
