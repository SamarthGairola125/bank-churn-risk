"""Loading and validating the raw dataset."""
import pandas as pd

from . import config as C

EXPECTED_COLUMNS = ["Year", "CustomerId", "Surname", "CreditScore", "Geography", "Gender",
                    "Age", "Tenure", "Balance", "NumOfProducts", "HasCrCard",
                    "IsActiveMember", "EstimatedSalary", "Exited"]


def load_raw(path=C.RAW_DATA) -> pd.DataFrame:
    df = pd.read_csv(path)
    validate(df)
    return df


def validate(df: pd.DataFrame) -> None:
    """Fail loudly if the file is not the dataset we expect."""
    missing = set(EXPECTED_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    if not df[C.TARGET].isin([0, 1]).all():
        raise ValueError("Target must be binary 0/1")
    if df["CustomerId"].duplicated().any():
        raise ValueError("Duplicate CustomerId values found")


def validate_scoring_input(df: pd.DataFrame) -> list[str]:
    """Return a list of human-readable problems with a batch to be scored (empty = OK)."""
    problems = []
    missing = [c for c in C.RAW_FEATURES if c not in df.columns]
    if missing:
        return [f"Missing required columns: {', '.join(missing)}"]
    if df[C.RAW_FEATURES].isna().any().any():
        cols = df[C.RAW_FEATURES].columns[df[C.RAW_FEATURES].isna().any()].tolist()
        problems.append(f"Missing values in: {', '.join(cols)}")
    bad_geo = set(df["Geography"].dropna()) - set(C.GEOGRAPHIES)
    if bad_geo:
        problems.append(f"Unknown Geography values: {sorted(bad_geo)}")
    bad_gender = set(df["Gender"].dropna()) - set(C.GENDERS)
    if bad_gender:
        problems.append(f"Unknown Gender values: {sorted(bad_gender)}")
    for col, (lo, hi) in C.INPUT_BOUNDS.items():
        s = pd.to_numeric(df[col], errors="coerce")
        if s.isna().any():
            problems.append(f"Non-numeric values in {col}")
        elif ((s < lo) | (s > hi)).any():
            problems.append(f"{col} outside the range seen in training ({lo}-{hi}); "
                            f"scores for those rows are extrapolations")
    return problems
