"""Feature engineering as a scikit-learn transformer, so notebooks and the app share one code path."""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from . import config as C

# Features named in the brief
BRIEF_FEATURES = ["BalanceToSalaryRatio", "ProductDensity", "EngagementProduct", "AgeTenure"]
# Project-specific additions motivated by the EDA
EXTRA_FEATURES = ["IsZeroBalance", "ThreePlusProducts", "InactiveAge"]
ALL_ENGINEERED = BRIEF_FEATURES + EXTRA_FEATURES

FEATURE_DESCRIPTIONS = {
    "BalanceToSalaryRatio": "Balance / (EstimatedSalary + 1): how much of a year's salary is held at the bank",
    "ProductDensity": "NumOfProducts / (Tenure + 1): products acquired per year of relationship",
    "EngagementProduct": "IsActiveMember x NumOfProducts: product depth counted only for active customers",
    "AgeTenure": "Age x Tenure: interaction between life stage and relationship length",
    "IsZeroBalance": "1 if Balance == 0 (direction tested, not assumed)",
    "ThreePlusProducts": "1 if NumOfProducts >= 3 (the empirical cliff)",
    "InactiveAge": "Age if inactive, else 0: captures the age x inactivity interaction found in EDA",
}


def add_features(df: pd.DataFrame, features=ALL_ENGINEERED) -> pd.DataFrame:
    out = df.copy()
    calc = {
        "BalanceToSalaryRatio": lambda d: d["Balance"] / (d["EstimatedSalary"] + 1.0),
        "ProductDensity": lambda d: d["NumOfProducts"] / (d["Tenure"] + 1.0),
        "EngagementProduct": lambda d: d["IsActiveMember"] * d["NumOfProducts"],
        "AgeTenure": lambda d: d["Age"] * d["Tenure"],
        "IsZeroBalance": lambda d: (d["Balance"] == 0).astype(int),
        "ThreePlusProducts": lambda d: (d["NumOfProducts"] >= 3).astype(int),
        "InactiveAge": lambda d: d["Age"] * (1 - d["IsActiveMember"]),
    }
    for f in features:
        out[f] = calc[f](out)
    return out


class FeatureEngineer(BaseEstimator, TransformerMixin):
    """Selects raw model inputs and appends the chosen engineered features.

    Stateless (nothing is learned), so it cannot leak information between data splits.
    """

    def __init__(self, features=tuple(ALL_ENGINEERED), drop=()):
        self.features = features
        self.drop = drop

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        X = pd.DataFrame(X).copy()
        X = X[[c for c in C.RAW_FEATURES if c in X.columns]]
        for col in C.NUMERIC:
            X[col] = pd.to_numeric(X[col])
        X = add_features(X, list(self.features))
        return X.drop(columns=list(self.drop), errors="ignore")

    def get_feature_names_out(self, input_features=None):
        cols = [c for c in C.RAW_FEATURES if c not in self.drop] + \
               [f for f in self.features if f not in self.drop]
        return np.array(cols, dtype=object)
