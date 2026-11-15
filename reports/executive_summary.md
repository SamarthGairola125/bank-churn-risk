---
title: "Customer Churn Risk Intelligence: Executive Summary"
author: "Samarth Gairola"
date: "Prepared for institutional and government stakeholders · Client brief: European Central Bank, via Unified Mentor · November 2026"
geometry: margin=2cm
fontsize: 10pt
colorlinks: true
header-includes:
  - \usepackage{float}
  - \floatplacement{figure}{H}
---

## The question

Which retail-bank customers are likely to leave, why, and how should a bank use that knowledge? We analysed **10,000 customers** of a European retail bank (France, Germany, Spain; one 2025 snapshot). **20.4%** of them left.

## What we built

- A **churn risk-scoring model** that gives every customer a probability of leaving, a risk tier and a plain-language explanation.
- An **interactive decision-support application** with a risk calculator, what-if simulator, portfolio view, budget-limited campaign planner, batch scoring, fairness audit and drift monitoring.
- A **research paper** documenting every test, including the hypotheses that failed.

## Headline results

| | |
|---|---|
| **Accuracy** (on 1,500 customers held back until the end) | Ranks churners above non-churners **87%** of the time (ROC-AUC 0.870, 95% CI 0.848–0.891). |
| **Targeting power** | Contacting the riskiest **10%** of customers reaches **41%** of all leavers; the riskiest **30%** reach **75%**. |
| **Trustworthy probabilities** | When the model says 30%, about 30% leave (calibration error 1.5%). |
| **Catch rate vs false alarms** | At the chosen setting, the model flags 21% of customers, catches **63%** of leavers, and **61%** of flagged customers really leave. |
| **Transparency** | The model is a *glass-box* model: every score can be broken down exactly into its causes. It is as accurate as the leading black-box methods (differences not statistically significant). |

## Where the risk is

1. **Product holding is the strongest signal.** Customers with **two products** are the most loyal (≈8% leave). Customers with **three or four products** leave at **83–100%**, although these are small groups (326 customers). This points to possible over-selling or product-suitability problems, not a case for more cross-selling.
2. **Disengagement in mid-to-later life.** Inactive customers aged 51+ leave at **over 80%**. Active customers of the same age leave at 12–34%. The engagement gap is far larger for older customers than for younger ones.
3. **Germany churns about twice as much** as France or Spain (32% vs 16–17%).
4. **Four high-risk personas need different responses:** disengaged depositors (the largest group and the most balance at stake), empty-account single-product customers, active but at-risk mature customers, and over-bundled multi-product customers.

![Churn by age band and activity: inactivity in later life is the most fragile relationship.](figures/04_age_activity_interaction.png){width=65%}

## A warning about reading dashboards

Customers with a **zero balance** appear *less* likely to leave (14% vs 24%). This is misleading. German customers, who leave most, never have zero balances, and zero-balance customers mostly hold two products. Compared like-for-like (same country, same number of products), zero-balance customers are slightly **more** likely to leave. **Raw segment churn rates in this portfolio can point the wrong way.** Decisions should rely on the model's like-for-like view, not on single-variable dashboards.

## Using the scores responsibly

- **Reliability flags.** For about 8% of customers the model cannot make a confident call. These are flagged for human review; such customers are misclassified 50% of the time, compared with 12% for the rest.
- **Fairness.** The model catches leavers equally well among women and men (63% vs 64%). Women are flagged more often because more of them actually leave, which produces more false alarms for women. Removing gender from the model narrows that gap but makes probabilities less accurate by gender. This is a policy choice for compliance, not a technical one. We present both options.
- **Prediction is not persuasion.** A high-risk customer is not necessarily one an offer can retain. The model identifies *who is at risk*, not *who can be saved*. The app's "what-if" results show how the score responds to a change, not what an intervention would achieve.
- **Economics are assumptions.** The data contains no customer value, offer cost or offer success rate. The campaign planner makes these explicit inputs. The profit-optimal campaign size swings from about 11% to 85% of customers depending on them.
- **Regulatory position.** A retention-marketing model is not, on its face, the creditworthiness assessment listed as high-risk in Annex III 5(b) of the EU AI Act. That would change if the scores fed lending or pricing decisions. It does profile individuals, so documentation, human oversight and fairness monitoring are built in. Legal review is advised before deployment.

## Recommendations

1. **Pilot a risk-based retention programme on the top 10–20% of scores, with a randomised control group.** This is the only way to measure what retention offers actually achieve, and it enables "uplift" targeting of persuadable customers.
2. **Review product suitability for 3+ product customers** before any further cross-selling.
3. **Prioritise re-engagement of inactive customers aged 45+, with a focus on Germany.**
4. **Route "uncertain" scores to relationship managers** instead of automated campaigns.
5. **Agree the fairness policy** (whether gender may be used as an input) with compliance, and monitor error rates by group every month.
6. **Monitor monthly** with both stability indices and statistical tests on inputs and scores. Our tests showed the common stability index alone can miss a sharp drop in customer engagement.
7. **Invest in data:** exit dates, transaction histories and real customer value would enable time-to-churn modelling, true out-of-time validation and real profit estimates.

## What this analysis does not show

This is one bank's customer snapshot. It does **not** measure deposit flight across the euro area or systemic risk, and expected-churn totals are not deposit-outflow forecasts. All findings are statistical associations, not proven causes. The dataset is a widely used public benchmark, so findings should be validated on a real portfolio before use.
