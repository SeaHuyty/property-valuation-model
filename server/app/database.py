from functools import lru_cache
from pathlib import Path

import pandas as pd

LAB = Path(__file__).resolve().parents[2] / "laboratory"
DATA_PATH = LAB / "data" / "clean" / "data_filtered.csv"
GALLERY_PATH = LAB / "data" / "clean" / "data_with_image.csv"


@lru_cache
def listings() -> pd.DataFrame:
    return pd.read_csv(DATA_PATH, encoding="utf-8-sig")


@lru_cache
def comparable_listings() -> pd.DataFrame | None:
    if not GALLERY_PATH.exists():
        return None
    data = pd.read_csv(GALLERY_PATH, encoding="utf-8-sig", keep_default_na=False,
                       na_values=[], dtype={"url": str, "image_url": str, "image_urls": str})
    return data[data["image_url"].str.startswith("http")]
