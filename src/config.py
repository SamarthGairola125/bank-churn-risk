"""Single source of truth for paths, seeds and column definitions."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DATA = ROOT / "data" / "raw" / "European_Bank.csv"
SPLIT_DIR = ROOT / "data" / "splits"
MODEL_DIR = ROOT / "models"
FIG_DIR = ROOT / "reports" / "figures"
RESULTS_DIR = ROOT / "reports" / "results"

SEED = 42

TARGET = "Exited"
ID_COLS = ["CustomerId", "Surname"]
CONSTANT_COLS = ["Year"]          # equals 2025 for every row -> no information
CATEGORICAL = ["Geography", "Gender"]
NUMERIC = ["CreditScore", "Age", "Tenure", "Balance", "NumOfProducts",
           "HasCrCard", "IsActiveMember", "EstimatedSalary"]
RAW_FEATURES = CATEGORICAL + NUMERIC

# Features a bank can plausibly influence vs. ones it cannot (used by what-if tools)
ACTIONABLE = ["IsActiveMember", "NumOfProducts", "HasCrCard", "Balance"]
IMMUTABLE = ["Age", "Gender", "Geography", "Tenure", "CreditScore", "EstimatedSalary"]

# Split sizes (rows), agreed in the project plan
SPLIT_SIZES = {"train": 6000, "batch1_validation": 1500,
               "batch2_test": 1500, "batch3_monitoring": 1000}

# Valid input ranges observed in the data (used to guard app inputs)
INPUT_BOUNDS = {
    "CreditScore": (350, 850), "Age": (18, 92), "Tenure": (0, 10),
    "Balance": (0.0, 260000.0), "NumOfProducts": (1, 4),
    "HasCrCard": (0, 1), "IsActiveMember": (0, 1),
    "EstimatedSalary": (0.0, 200000.0),
}
GEOGRAPHIES = ["France", "Germany", "Spain"]
GENDERS = ["Female", "Male"]
