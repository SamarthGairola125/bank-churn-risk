"""Model factory: every model is one Pipeline(feature engineering -> preprocessing -> estimator)."""
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

from . import config as C
from .features import ALL_ENGINEERED, FeatureEngineer

SCALE_MODELS = {"logistic_regression"}


def make_preprocessor(scale: bool, drop=()):
    cats = [c for c in C.CATEGORICAL if c not in drop]
    ohe = OneHotEncoder(drop="first", handle_unknown="ignore", sparse_output=False)
    num = "passthrough" if not scale else StandardScaler()
    return ColumnTransformer(
        [("cat", ohe, cats)],
        remainder=num, verbose_feature_names_out=False)


def make_estimator(name: str, class_weight="balanced", seed: int = C.SEED, **params):
    if name == "logistic_regression":
        return LogisticRegression(max_iter=2000, class_weight=class_weight, C=params.get("C", 1.0))
    if name == "decision_tree":
        return DecisionTreeClassifier(max_depth=params.get("max_depth", 5),
                                      min_samples_leaf=params.get("min_samples_leaf", 40),
                                      class_weight=class_weight, random_state=seed)
    if name == "random_forest":
        return RandomForestClassifier(n_estimators=params.get("n_estimators", 400),
                                      max_depth=params.get("max_depth", 10),
                                      min_samples_leaf=params.get("min_samples_leaf", 5),
                                      class_weight=class_weight, n_jobs=-1, random_state=seed)
    if name == "hist_gradient_boosting":
        return HistGradientBoostingClassifier(learning_rate=params.get("learning_rate", 0.05),
                                              max_depth=params.get("max_depth", 4),
                                              max_iter=params.get("max_iter", 300),
                                              l2_regularization=params.get("l2", 1.0),
                                              class_weight=class_weight, random_state=seed)
    if name == "xgboost":
        from xgboost import XGBClassifier
        spw = params.get("scale_pos_weight", 3.9 if class_weight == "balanced" else 1.0)
        return XGBClassifier(n_estimators=params.get("n_estimators", 400),
                             learning_rate=params.get("learning_rate", 0.03),
                             max_depth=params.get("max_depth", 4),
                             subsample=0.8, colsample_bytree=0.8,
                             min_child_weight=params.get("min_child_weight", 5),
                             reg_lambda=params.get("reg_lambda", 1.0),
                             scale_pos_weight=spw, eval_metric="logloss",
                             random_state=seed, n_jobs=-1)
    if name == "ebm":
        from interpret.glassbox import ExplainableBoostingClassifier
        return ExplainableBoostingClassifier(interactions=10, random_state=seed)
    raise ValueError(f"Unknown model {name}")


def make_pipeline(name: str, features=tuple(ALL_ENGINEERED), drop=(), class_weight="balanced",
                  smote: bool = False, **params):
    steps = [("features", FeatureEngineer(features=features, drop=drop)),
             ("prep", make_preprocessor(scale=name in SCALE_MODELS, drop=drop))]
    if smote:
        from imblearn.over_sampling import SMOTE
        from imblearn.pipeline import Pipeline as ImbPipeline
        steps.append(("smote", SMOTE(random_state=C.SEED)))
        steps.append(("model", make_estimator(name, class_weight=None, **params)))
        return ImbPipeline(steps)
    steps.append(("model", make_estimator(name, class_weight=class_weight, **params)))
    pipe = Pipeline(steps)
    pipe.set_output(transform="pandas")
    return pipe
