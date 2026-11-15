"""Four-way stratified split: train / batch1 validation / batch2 test / batch3 monitoring.

Stratification key = Exited x Geography x Gender (12 strata). Stratifying on the target alone
keeps the churn rate equal across piles; adding Geography and Gender also keeps the subgroup
mix equal, which the fairness audit and the regional analysis depend on (their per-group
metrics would otherwise be computed on piles with different group sizes).
"""
import json

import pandas as pd
from sklearn.model_selection import train_test_split

from . import config as C


def strat_key(df: pd.DataFrame) -> pd.Series:
    return df[C.TARGET].astype(str) + "_" + df["Geography"] + "_" + df["Gender"]


def make_split(df: pd.DataFrame, seed: int = C.SEED) -> dict[str, list[int]]:
    sizes = C.SPLIT_SIZES
    idx = df.index
    train_idx, rest_idx = train_test_split(
        idx, train_size=sizes["train"], stratify=strat_key(df), random_state=seed)
    rest = df.loc[rest_idx]
    b1_idx, rest2_idx = train_test_split(
        rest_idx, train_size=sizes["batch1_validation"], stratify=strat_key(rest),
        random_state=seed)
    rest2 = df.loc[rest2_idx]
    b2_idx, b3_idx = train_test_split(
        rest2_idx, train_size=sizes["batch2_test"], stratify=strat_key(rest2),
        random_state=seed)
    return {"train": sorted(map(int, train_idx)),
            "batch1_validation": sorted(map(int, b1_idx)),
            "batch2_test": sorted(map(int, b2_idx)),
            "batch3_monitoring": sorted(map(int, b3_idx))}


def save_split(split: dict, path=None) -> None:
    path = path or C.SPLIT_DIR / "split_indices.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump({"seed": C.SEED, "stratify": "Exited x Geography x Gender",
                   "indices": split}, f)


def load_split(path=None) -> dict[str, list[int]]:
    path = path or C.SPLIT_DIR / "split_indices.json"
    with open(path) as f:
        return json.load(f)["indices"]


def get_frames(df: pd.DataFrame, split: dict | None = None) -> dict[str, pd.DataFrame]:
    split = split or load_split()
    return {name: df.loc[ix] for name, ix in split.items()}


if __name__ == "__main__":
    from .data import load_raw
    data = load_raw()
    s = make_split(data)
    save_split(s)
    for k, v in s.items():
        print(k, len(v), round(data.loc[v, C.TARGET].mean(), 4))
