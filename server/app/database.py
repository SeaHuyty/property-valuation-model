"""Read-only access to the cleaned listings. A CSV is enough, so there is no database server."""
from functools import lru_cache
from pathlib import Path

import pandas as pd

LAB = Path(__file__).resolve().parents[2] / "laboratory"
DATA_PATH = LAB / "data" / "clean" / "data_filtered.csv"


@lru_cache
def listings() -> pd.DataFrame:
    """The training dataset, loaded once. Do not modify the returned frame."""
    return pd.read_csv(DATA_PATH, encoding="utf-8-sig")
