# Hypothesis Register

Written before exploratory charts were produced. Tested on the 6,000 training rows; p-values Holm-corrected across all ten tests. Full output: `notebooks/01_eda.ipynb` §10.

| ID | Hypothesis (predicted direction) | Test | Effect size | p (Holm) | Verdict |
|---|---|---|---|---|---|
| H1 | Germany churns more than France and Spain | χ², Cramér's V | 0.17 | <0.001 | Supported |
| H2 | Women churn more than men | χ², Cramér's V | 0.11 | <0.001 | Supported |
| H3 | Churn vs age is non-linear, peaking 51–60 | χ², Cramér's V | 0.35 | <0.001 | Supported |
| H4 | 2 products lowest churn; 3+ highest | χ², Cramér's V | 0.40 | <0.001 | Supported |
| H5 | Inactive members churn more | χ², Cramér's V | 0.16 | <0.001 | Supported |
| H6 | Zero balance → **higher** churn (dormancy) | χ², Cramér's V; CMH; nested logits | 0.12 | <0.001 | **Rejected in raw data (opposite direction); reverses to OR 1.40 after controlling for country and products (Simpson's paradox)** |
| H7 | Credit-card ownership: no association | χ², Cramér's V | 0.01 | 0.37 | Supported |
| H8 | Salary: no association | Mann–Whitney, rank-biserial | 0.03 | 0.28 | Supported |
| H9 | Age × activity interaction exists | Logistic interaction term | OR 0.92 / year | <0.001 | Supported |
| H10 | Tenure: weak or no association | Mann–Whitney, rank-biserial | 0.05 | 0.035 | Weak association (negligible effect) |
