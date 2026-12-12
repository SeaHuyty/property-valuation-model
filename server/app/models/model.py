"""The price model behind the API.

This is the only file that knows which model is used. To switch to gradient boosting,
keep `predict_price` and `price_range` and change what is loaded inside them.
"""
import sys
from functools import lru_cache

import numpy as np
import pandas as pd

from app.database import LAB, listings

sys.path.insert(0, str(LAB))  # the training code lives in laboratory/
from engines.neural_network.inference import PricePredictor  # noqa: E402

MODEL_DIR = LAB / "models" / "neural_network" / "filtered"
RANGE_COVERAGE = 0.8


@lru_cache
def predictor() -> PricePredictor:
    return PricePredictor(MODEL_DIR / "model.pt")


@lru_cache
def _error_band() -> tuple[float, float]:
    """10th and 90th percentile of actual / predicted on the model's own test rows."""
    test = pd.read_csv(MODEL_DIR / "test_predictions.csv")
    low, high = (test["actual"] / test["predicted"]).quantile([0.1, 0.9])
    return float(low), float(high)


def _features(data: dict) -> dict:
    """Turn user input into the training columns, filling gaps the way the training data did."""
    row = dict(data)
    same_type = listings()[listings()["property_type"] == row["property_type"]]
    is_condo = row["property_type"] == "Condo"

    def fill(column: str) -> bool:
        """Use the type's median when the value is absent. Returns True if it was absent."""
        if row[column] is not None:
            return False
        row[column] = float(np.median(same_type[column]))
        return True

    row["bedrooms_missing"] = int(fill("bedrooms"))
    row["bathrooms_missing"] = int(fill("bathrooms"))
    row["area_m2_missing"] = 0  # area is required

    if is_condo:  # condos have a floor but no plot
        row["land_width_m"] = row["land_length_m"] = 0.0
        row["land_dims_missing"] = 0
        row["floor_level_missing"] = int(fill("floor_level"))
    else:
        row["floor_level"] = 0
        row["floor_level_missing"] = 0
        width_missing, length_missing = fill("land_width_m"), fill("land_length_m")
        row["land_dims_missing"] = int(width_missing or length_missing)

    row["in_borey"] = int(row["borey_name"] != "No Borey")
    return {key: int(value) if isinstance(value, bool) else value for key, value in row.items()}


def predict_price(data: dict) -> float:
    return predictor().predict([_features(data)])[0]


def price_range(price: float) -> tuple[float, float]:
    low, high = _error_band()
    return price * low, price * high
