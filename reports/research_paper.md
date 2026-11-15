---
title: "Beyond the Churn Score: Confounding, Glass-Box Modelling and Decision-Aware Evaluation for Retail-Bank Customer Attrition"
author: "Samarth Gairola"
date: "Data Science Internship, Unified Mentor · Client brief: European Central Bank · November 2026"
abstract: |
  We build and evaluate a churn risk-scoring system for 10,000 customers of a European retail bank (one 2025 snapshot; France, Germany, Spain; 20.4% churn). Unlike typical treatments of this widely used dataset, the study (i) uses a four-way stratified split with a sealed test set and a separate monitoring batch, with all exploratory hypothesis tests run on training data only; (ii) pre-registers ten hypotheses; (iii) selects models with a rule fixed in advance that combines statistical equivalence, expected campaign profit and probability quality; and (iv) adds a reliability layer, a fairness audit and tested drift monitoring. Four findings stand out. First, the apparently protective effect of a zero balance is a Simpson's paradox: the raw odds ratio of 0.51 reverses to 1.40 (95% CI 1.17–1.69) once country and product count are held fixed. Second, all four engineered features prescribed by the brief fail an ablation test, while two features derived from the exploratory analysis raise logistic-regression ROC-AUC from 0.772 to 0.840. Third, an Explainable Boosting Machine (a glass-box additive model) is statistically indistinguishable from gradient boosting and XGBoost, so it was selected. On the sealed test set it achieves ROC-AUC 0.870 (95% CI 0.848–0.891), recall 0.63 and precision 0.61, with near-perfect calibration (ECE 0.015). Fourth, Mondrian conformal prediction achieves 89.7% coverage against a 90% target in every country, and the customers it flags as uncertain are misclassified at four times the base rate. We show the fairness trade-off empirically (removing Gender narrows false-positive gaps but worsens calibration) and that a standard PSI monitor misses a large engagement drop. All economic quantities are explicit assumptions. Results are associations in observational data, not causal effects.
geometry: margin=2.2cm
fontsize: 10pt
linestretch: 1.1
numbersections: true
colorlinks: true
header-includes:
  - \usepackage{float}
  - \floatplacement{figure}{H}
  - \usepackage{booktabs}
---

# Introduction

Customer attrition erodes retail-bank revenue, cross-selling potential and funding stability. Most churn analysis is retrospective (it explains who left); the brief for this project asks instead for a *predictive* system that assigns calibrated churn probabilities before customers leave, explains them, and supports scenario analysis.

The dataset used here is a version of a widely circulated public bank-churn dataset (the "Churn Modelling" data, with a constant `Year` column added). Thousands of public notebooks report ROC-AUC values in the mid-0.80s on it, so predictive accuracy alone cannot be this project's contribution. We focus instead on four questions that standard treatments rarely ask:

1. **Do raw segment comparisons in this data mislead?** (They do: Section 4.3.)
2. **Do the engineered features in the brief actually help?** (They do not: Section 5.1.)
3. **Can an interpretable model match black-box accuracy?** (Yes: Section 5.3.)
4. **How should a bank act on the scores**: how reliable is each prediction, is the model fair, how should a budget be allocated, and would drift be detected? (Sections 6–8.)

**Scope boundary.** The data describes one bank's customers. Nothing here measures euro-area deposit flight or systemic risk, and summed churn probabilities are not deposit-outflow forecasts.

# Data

The file contains 10,000 customers and 14 columns: `CreditScore`, `Geography` (France 5,014; Germany 2,509; Spain 2,477), `Gender`, `Age` (18–92), `Tenure` (0–10 years), `Balance`, `NumOfProducts` (1–4), `HasCrCard`, `IsActiveMember`, `EstimatedSalary`, the target `Exited`, two identifiers (`CustomerId`, `Surname`) and `Year`.

**Data quality.** There are no missing values and no duplicate rows, and every CustomerId is unique. `Year` equals 2025 for every row and carries no information. Identifiers were removed; `Surname` could also act as an ethnicity proxy. Overall churn is 20.37% (2,037 customers). Two structural facts matter later: **no German customer has a zero balance** (minimum German balance ≈ €27,288), and `EstimatedSalary` is almost uniformly distributed (≈ €12 to €200,000), a likely sign of synthetic generation.

**What the data cannot tell us.** It is a single cross-section: we observe *whether* a customer left, not *when*, and there are no transactions, interventions or customer values. It is also unknown whether `IsActiveMember` and `NumOfProducts` were recorded before the decision to leave, so leakage cannot be ruled out.

# Methodology

## Partitioning and the anti-snooping protocol

The data was split once (seed 42) into training (6,000), validation "Batch 1" (1,500), sealed test "Batch 2" (1,500) and monitoring "Batch 3" (1,000). Stratification used the joint key *Exited × Geography × Gender* (12 strata), so every partition has the same churn rate (20.4%), German share (25.1%) and female share (45.4%) to within 0.2 percentage points. The fairness and regional analyses depend on comparable group sizes.

The split was made **before** pattern exploration. Data-quality checks use all rows; every hypothesis test and chart in Section 4 uses training rows only. All preprocessing lives inside one scikit-learn pipeline fitted on training data; tuning uses 5-fold stratified cross-validation inside the training rows; Batch 1 is used for model selection, calibration and threshold choice; **Batch 2 was evaluated exactly once**; Batch 3 was opened only for the monitoring simulation.

## Hypotheses and statistical testing

Ten hypotheses were written down with predicted directions before analysis (Table 1). Categorical associations use χ² tests with Cramér's V as the effect size; continuous ones use Mann–Whitney U with rank-biserial correlation; the age × activity interaction uses a logistic interaction term. P-values were Holm-corrected for multiple testing [@holm]. Proportions are reported with Wilson 95% intervals and sample sizes. The zero-balance question was examined further with a Cochran–Mantel–Haenszel test and nested logistic models.

## Models, imbalance and selection rule

Following the brief we fit logistic regression, a regularised decision tree, random forest, histogram gradient boosting and XGBoost. We added an **Explainable Boosting Machine** (EBM), a generalised additive model with automatically detected pairwise interactions whose per-feature contributions are exact and can be plotted [@lou2013; @nori2019]. Hyper-parameters were tuned by grid search on cross-validated log-loss.

Class imbalance was handled by comparing no reweighting, class weights and SMOTE [@chawla2002] (applied inside training folds only).

The **selection rule was fixed before the tuned comparison**:

1. Models whose Batch 1 ROC-AUC gap to the best has a paired-bootstrap 95% CI containing zero are treated as equivalent.
2. Among equivalent models, choose the highest Expected Maximum Profit (EMP) [@verbraken2013], treating values within 2% as ties.
3. Then choose the lowest Brier score.
4. Then choose the most interpretable model.

## Decision-aware evaluation

EMP measures the profit of a retention campaign that targets the top-ranked customers, integrated over uncertainty about the offer's success rate γ ~ Beta(α, β). We use Verbraken et al.'s reference parameters (customer value 200, incentive 10, contact cost 1, γ ~ Beta(6, 14), mean 0.30) as an *illustration only*. None of these quantities exist in the data, and Section 7 reports the sensitivity to them.

## Reliability, fairness and monitoring

- **Reliability.** Split conformal prediction [@vovk2005; @angelopoulos2021] with group-wise (Mondrian) quantiles by country was calibrated on Batch 1 at 90% confidence. Each customer receives a set {stay}, {churn} or {stay, churn} ("uncertain").
- **Disagreement.** Model disagreement is the standard deviation of the six models' probabilities.
- **Fairness.** The audit reports, by gender, country and age band: recall, false-positive rate, precision, flag rate and calibration. We also retrain the model without Gender.
- **Monitoring.** We compute the Population Stability Index (PSI) [@siddiqi2006] and KS/χ² tests, and inject four controlled drift scenarios to test whether the monitors detect change.

# Exploratory findings

## Segment patterns

On training data, Germany churns about twice as often as France and Spain (32.4% vs 16.2–16.6%), and women more than men. Churn by product count is U-shaped: 2 products is the safest group (≈7–8%), while 3 and 4 products churn at 83–100%. These last groups are small (326 customers in total across the full data), so their rates are fragile. Credit-card ownership shows no association (Cramér's V 0.01, p_Holm = 0.37).

![Churn rate by segment with 95% Wilson intervals (training rows).](figures/02_churn_by_segment.png){width=95%}

## Age and relationship fragility

Churn rises steeply between the early 40s and about 60, then falls. The fall after 60 comes almost entirely from active customers: **inactive** customers aged 51–60 and 61+ churn at 82% and 86%, while **active** customers of the same ages churn at 34% and 12% (Figure 2). The interaction is highly significant (p_Holm < 0.001). It is the clearest "relationship-strength" signal in the data, and it motivates the feature `InactiveAge` (age if inactive, otherwise 0).

![Churn by age band and activity: inactivity matters far more for older customers.](figures/04_age_activity_interaction.png){width=70%}

## The zero-balance paradox

Planning began from a plausible belief: a zero balance signals a dormant, disengaged customer, so H6 predicted *higher* churn. The raw data contradicts it: zero-balance customers churn at 13.9% versus 24.1% (Figure 3). But the comparison is confounded twice. High-churn Germany contains no zero-balance customers, and zero-balance customers are concentrated in the low-churn 2-product group. Table 2 shows the odds ratio moving as these confounders are controlled.

| Logistic model for churn | OR (zero vs positive balance) | 95% CI |
|---|---|---|
| Zero balance only | 0.51 | 0.44–0.59 |
| + country | 0.70 | 0.60–0.83 |
| + country + product count | **1.40** | **1.17–1.69** |
| + all main effects (incl. age², activity, gender) | 1.22 | 1.00–1.49 (p = 0.052) |

: Table 2. The zero-balance effect reverses direction once confounders are held fixed (training rows).

This is a Simpson's paradox. Compared with customers holding the same number of products in the same country, zero-balance customers are *more* likely to leave. With full adjustment the effect is small and borderline. The original intuition was not simply wrong; the raw comparison was misleading. The practical lesson for anyone reading churn dashboards is that a raw segment rate in this portfolio can point in the opposite direction from the conditional association. The EBM independently learned a *Balance × NumOfProducts* interaction, among its four most important terms, which is consistent with this finding.

![Raw zero-balance comparison (left) and by country (right): Germany has no zero-balance customers.](figures/05_zero_balance_confounding.png){width=90%}

## Hypothesis verdicts

| ID | Hypothesis | Effect size | p (Holm) | Verdict |
|---|---|---|---|---|
| H1 | Germany churns more | V = 0.17 | <0.001 | Supported |
| H2 | Women churn more | V = 0.11 | <0.001 | Supported |
| H3 | Age non-linear, peak 51–60 | V = 0.35 | <0.001 | Supported |
| H4 | 2 products lowest, 3+ highest | V = 0.40 | <0.001 | Supported |
| H5 | Inactive churn more | V = 0.16 | <0.001 | Supported |
| H6 | Zero balance → higher churn | V = 0.12 | <0.001 | Rejected in raw data; reverses conditionally (Table 2) |
| H7 | Credit card: no association | V = 0.01 | 0.37 | Supported |
| H8 | Salary: no association | r = 0.03 | 0.28 | Supported |
| H9 | Age × activity interaction | OR = 0.92/yr | <0.001 | Supported |
| H10 | Tenure: weak/none | r = 0.05 | 0.035 | Weak association |

: Table 1. Pre-registered hypotheses (training rows). V = Cramér's V; r = rank-biserial correlation.

# Feature engineering and modelling

## The brief's engineered features do not earn their place

Each engineered feature was added to the raw inputs (and removed from the full set) and evaluated by 5-fold cross-validated ROC-AUC for logistic regression and gradient boosting (Figure 4).

- **The four features prescribed by the brief do not help.** Balance-to-salary ratio, product density, engagement × products and age × tenure each changed AUC by at most ±0.002, within the fold-to-fold noise (SD ≈ 0.01). That is unsurprising given that salary carries no signal.
- **Two EDA-derived features help a lot.** `ThreePlusProducts` lifts logistic regression from 0.772 to 0.833, because it gives a linear model the U-shape it cannot learn. `InactiveAge` adds about 0.010. Together they bring logistic regression to 0.840.
- Gradient boosting is unaffected by any of them; it learns these shapes on its own.

The final feature set is the raw inputs plus these two. The brief's features are reported as **tested and rejected** rather than silently kept.

![Change in cross-validated ROC-AUC from adding each engineered feature.](figures/08_feature_ablation.png){width=95%}

## Class imbalance: rebalancing costs probability quality

Across logistic regression, gradient boosting and XGBoost, class weights and SMOTE changed cross-validated ROC-AUC by less than 0.005. Class weights, however, raised the mean predicted probability from the true 0.20 to 0.35–0.40, and expected calibration error from ≈0.01 to ≈0.15–0.19. SMOTE raised it to ≈0.02. Because the product is a probability, models were trained on the natural class mix and "who to flag" is handled by an explicit threshold.

## Model comparison

| Model | ROC-AUC (95% CI) | PR-AUC | Brier | Lift@10% | EMP / customer | Equivalent to best? |
|---|---|---|---|---|---|---|
| **EBM** | **0.877 (0.854–0.900)** | 0.749 | **0.094** | 4.31 | **7.74** | — |
| Hist. gradient boosting | 0.876 (0.854–0.898) | 0.743 | 0.095 | 4.25 | 7.70 | Yes |
| XGBoost | 0.875 (0.852–0.897) | 0.736 | 0.095 | 4.25 | 7.65 | Yes |
| Random forest | 0.871 (0.846–0.894) | 0.733 | 0.097 | 4.22 | 7.45 | Yes |
| Logistic regression | 0.852 (0.825–0.875) | 0.677 | 0.104 | 4.09 | 7.13 | No |
| Decision tree | 0.849 (0.823–0.875) | 0.664 | 0.104 | 4.25 | 7.05 | No |

: Table 3. Validation (Batch 1) comparison. EMP uses illustrative reference economics.

The four ensemble and additive models are statistically indistinguishable on ranking: every paired-bootstrap CI of the AUC gap includes zero. Logistic regression and the tree are significantly worse. Applying the pre-declared rule, the EBM had the highest EMP and the lowest Brier score, and it is also the most interpretable of the equivalent models. **Interpretability was obtained at no measurable cost in accuracy.** Post-hoc Platt or isotonic calibration did not improve the EBM's Brier score by the pre-set margin (0.0937 vs 0.0939), so the uncalibrated model was kept.

## Threshold choice

On Batch 1 the F1-maximising threshold is 0.295 (precision 0.64, recall 0.70, 22% of customers flagged). Alternatives are reported for different objectives:

- **Precision ≥ 70%** (threshold 0.37): recall 0.61, 18% flagged.
- **Profit-optimal under the illustrative economics** (threshold 0.20): recall 0.81, 31% flagged.

The app exposes the threshold so the business owner, not the modeller, makes this trade-off.

## Final evaluation on the sealed test set

| Metric (threshold 0.295) | Value | 95% bootstrap CI |
|---|---|---|
| ROC-AUC | 0.870 | 0.848–0.891 |
| PR-AUC | 0.700 | 0.652–0.749 |
| Brier score | 0.102 | 0.092–0.113 |
| Recall | 0.634 | 0.574–0.685 |
| Precision | 0.612 | 0.560–0.665 |
| F1 | 0.623 | 0.577–0.666 |

: Table 4. Batch 2 results, evaluated once. ECE = 0.015; accuracy = 0.843 (vs 0.796 for a model that predicts nobody leaves).

Test performance is slightly below validation (AUC 0.870 vs 0.877), as expected after selecting on validation. The difference lies within the confidence intervals. Contacting the top 10% of scored customers reaches 40.5% of all churners with 82.7% precision (lift 4.05). The top 30% reach 75%. Calibration on the test set is close to the diagonal (Figure 5).

![Sealed test set: confusion matrix, cumulative gains and calibration.](figures/13_test_set_results.png){width=100%}

# Explainability

**What the model learned.** The EBM's most important terms are product count, age, Germany, the Balance × products interaction, `InactiveAge`, gender and activity. Its exact shape functions reproduce the EDA:

- Age risk peaks around 55–62 (partial dependence ≈ 0.50) and falls to ≈ 0.18 by 80.
- Mean predicted risk by product count is 0.28, 0.11, 0.73 and 0.95 for 1–4 products.

**Do explanations agree across model families?** Aggregated to input level, EBM term importance and XGBoost SHAP importance [@lundberg2017] rank the inputs almost identically (Spearman ρ = 0.98). Agreement with logistic-regression coefficients is lower (ρ = 0.67), because the linear model cannot express age's curve and so under-weights it. Agreement between two structurally different flexible models is evidence that the drivers reflect the data rather than one algorithm's quirks.

![Share of importance by input across three model families.](figures/17_explanation_stability.png){width=80%}

**Actionable sensitivity, not causal effect.** Among inactive high-risk validation customers, setting `IsActiveMember` to 1 lowers mean predicted risk from 0.63 to 0.38 and moves 44% below the threshold. Moving single-product high-risk customers to two products lowers it from 0.56 to 0.31. These are statements about the *model's* response with other inputs held fixed. People who become active or buy a second product may differ in unobserved ways, so this is not evidence that a campaign would cause retention. That requires a randomised experiment (Section 9).

# Fairness and reliability

**Fairness audit (sealed test set, threshold 0.295).**

- **Gender.** Recall is essentially equal for women and men (0.632 vs 0.637), and calibration is equally good (ECE 0.021 vs 0.023). But women are flagged more often (27% vs 16%) and have a higher false-positive rate (0.147 vs 0.070), because their observed churn rate is higher (25.1% vs 16.5%).
- **Country.** Recall ranges from 0.54 (Spain) to 0.75 (Germany), with a similar pattern.

This is the known impossibility result: when base rates differ, a score cannot be calibrated within groups *and* equalise error rates [@kleinberg2016; @chouldechova2017].

Retraining without Gender as an input cut the gender false-positive-rate gap on validation from 0.052 to 0.019, but increased the between-gender calibration gap from 0.006 to 0.030 and reduced AUC from 0.877 to 0.873. Neither version is "fair" in every sense. The choice depends on the intended use and should involve legal and compliance review. We keep Gender for auditing and present both options.

**Reliability.** Mondrian conformal sets achieved 89.7% test coverage against the 90% target (France 89.8%, Germany 89.6%, Spain 89.5%) and labelled 7.8% of test customers "uncertain". On validation, uncertain customers were misclassified 50% of the time versus 11.6% for the rest. Customers in the top quartile of model disagreement had a 28.3% error rate versus 3.5% in the bottom quartile. Both signals identify where human review adds most value, and the app displays them alongside each score.

# Decision intelligence

**Personas.** K-means on high-risk training customers selected k = 4: the best silhouette score (0.216) among solutions that are identical across random seeds (adjusted Rand index = 1). The four personas need different responses:

1. **Disengaged depositors** (n = 612; inactive, mean balance ≈ €121k, 57% German): the largest value at stake; re-engagement.
2. **Empty-account single-product** (n = 279; France/Spain only): low-cost digital nudges.
3. **Active but at-risk mature customers** (n = 260; mean age 50): relationship-manager review and a pricing check.
4. **Over-bundled multi-product** (n = 189; 3+ products, 89% observed churn): a product-suitability problem, where further cross-selling is the wrong response.

**Budget allocation.** With a uniform cost per contact, ranking customers by expected net value (calibrated probability × success rate × assumed value − costs) and contacting them until the budget runs out solves the allocation problem optimally. Ranking by expected value rather than risk alone reaches slightly fewer churners but more value at risk (e.g. at €2,000: 138 vs 149 churners, but €186k vs €165k of probability-weighted value). 60–90% of the selected customers overlap between the two rules.

**Sensitivity.** The profit-optimal campaign size is driven by assumptions, not by the model. Across assumed success rates of 10–50% and customer values of 100–800, the optimal share of customers to contact ranges from about 11% to 85% (Figure 7). The model supplies the ranking; finance must supply the economics.

![EMP and optimal contact share under different assumed economics (validation).](figures/21_profit_sensitivity.png){width=95%}

**Monitoring.**

- **Batch 3 performance:** AUC 0.858, F1 0.647, flag rate 21%, consistent with test results.
- **No false alarms:** all PSIs are below 0.02.
- **Detection:** PSI caught three of four injected shifts (population ageing 5 years: 0.28; more German customers: 0.23; balances −20%: 0.54). It **missed** a drop in which 25% of active customers became inactive (PSI 0.073), which only the two-sample test detected. Prediction-level PSI stayed below 0.10 in every scenario, even when ageing raised mean predicted churn from 19.6% to 25.2%.
- **Recommendation:** monitor with PSI *and* statistical tests on inputs and scores, and track mean predicted churn as a KPI.

# Regulatory and governance considerations

Under the EU AI Act (Regulation (EU) 2024/1689), Annex III point 5(b) classifies as high-risk AI systems intended to evaluate the creditworthiness of natural persons or establish their credit score. A churn model used for retention marketing is not, on its face, a creditworthiness assessment. Its classification depends on its intended purpose, and it could change if scores were used in lending or pricing decisions. The system does profile natural persons, which strengthens the case for the documentation, human-oversight and fairness controls implemented here (model card, exact explanations, reliability flags, decision-support framing). Application timelines for high-risk obligations have been subject to revision, so the official text should be checked before deployment. This section is not legal advice.

# Limitations

- **Single cross-sectional snapshot.** There is no time-to-churn, so survival or hazard models are not identifiable: tenure is measured at snapshot time, not at exit, and censoring is unknown. Batch 3 is a random slice of the same snapshot, not a future period.
- **Observational data.** All drivers are associations. Activation and product effects are model sensitivities, not intervention effects.
- **Possible leakage or artifacts.** The timing of `IsActiveMember` and `NumOfProducts` relative to exit is unknown. The 100% churn of 4-product customers (n = 60) is implausible for a real bank. Salary appears synthetic.
- **No economic data.** Customer value, costs and offer success rates are assumptions; all profit figures are illustrative.
- **Small subgroups** (3–4 products, 61+) have wide intervals.
- **Public benchmark dataset.** Results may not transfer to a real portfolio.

# Conclusion and future work

A glass-box EBM delivers black-box-level discrimination (test AUC 0.870) with near-perfect calibration and exact explanations, so interpretability did not have to be traded for accuracy. The more important results are methodological:

- raw segment comparisons can reverse direction (the zero-balance Simpson's paradox);
- prescribed features should be ablated rather than assumed;
- rebalancing harms probability quality;
- reliability flags identify where errors concentrate;
- fairness metrics trade off against one another; and
- standard drift monitors can miss commercially important change.

**Future work:**

1. A randomised retention experiment, enabling uplift modelling to target *persuadable* customers rather than merely high-risk ones.
2. Longitudinal data (transactions, exit dates) for survival modelling and genuine out-of-time validation.
3. Real customer-value data for instance-dependent profit evaluation.
4. Evaluation of tabular foundation models such as TabPFN [@hollmann2025], whose reported strengths fall in this dataset's size range.

# References {-}

::: {#refs}
:::
