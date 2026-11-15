# Model Card: Churn Risk Model (EBM v1)

**Intended use:** decision support for retail-bank retention teams. It ranks customers by estimated probability of leaving and explains each estimate. Outputs are reviewed by people before any action.
**Out of scope:** credit decisions, pricing, eligibility for any product or service, automated adverse actions, euro-area or systemic deposit-risk estimation.

| Item | Detail |
|---|---|
| Model | Explainable Boosting Machine (InterpretML 0.7.8), 10 pairwise interactions, natural class mix |
| Inputs | CreditScore, Geography, Gender, Age, Tenure, Balance, NumOfProducts, HasCrCard, IsActiveMember, EstimatedSalary, plus engineered ThreePlusProducts and InactiveAge |
| Output | Churn probability (0–1), tier (Low < 0.15 ≤ Medium < 0.295 ≤ High < 0.70 ≤ Very high), 90% conformal reliability set, persona (if high risk) |
| Training data | 6,000 customers (stratified), single 2025 snapshot, public benchmark dataset |
| Validation | 1,500 customers: model selection, threshold, conformal calibration |
| Test (once) | 1,500 customers: ROC-AUC 0.870 (0.848–0.891), PR-AUC 0.700, Brier 0.102, ECE 0.015, recall 0.63, precision 0.61 |
| Monitoring batch | 1,000 customers: ROC-AUC 0.858; no drift detected |

## Fairness (test set, threshold 0.295)
| Group | Churn rate | Recall | FPR | ECE |
|---|---|---|---|---|
| Female | 25.1% | 0.632 | 0.147 | 0.021 |
| Male | 16.5% | 0.637 | 0.070 | 0.023 |
| France | 16.1% | 0.570 | 0.063 | 0.011 |
| Germany | 32.4% | 0.746 | 0.209 | 0.025 |
| Spain | 16.9% | 0.540 | 0.097 | 0.028 |

Higher flag rates for women and German customers follow their higher observed churn; calibration is similar across groups. Removing Gender narrows the FPR gap but worsens calibration by gender. The choice should be made with compliance input.

## Known limitations and risks
Associations, not causes · possible timing leakage in IsActiveMember/NumOfProducts · 3–4-product and 61+ groups are small · no future-period validation · what-if outputs are model sensitivities, not intervention effects · economics in the campaign planner are assumptions.

## Monitoring plan
Monthly PSI and KS/χ² on all inputs and on scores; track mean predicted churn by segment; investigate at PSI ≥ 0.10 or p < 0.01; review retraining at PSI ≥ 0.25; recompute calibration and group error rates once outcome labels arrive.

## Regulatory note
Retention marketing is not, on its face, creditworthiness assessment (EU AI Act Annex III 5(b)), but classification depends on intended purpose. The system profiles natural persons; human oversight, documentation and fairness monitoring are built in. Not legal advice.
