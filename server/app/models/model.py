"""The price models behind the API: gradient-boosting ensembles, one for condos, one for landed property (every other type).

Each is trained on all of its segment's rows (laboratory/engines/gradient_boosting/train.py); the price range comes from
the same recipe's cross-validated (out-of-fold) errors."""
import sys
from functools import lru_cache

import numpy as np
import pandas as pd

from app.database import LAB, listings

sys.path.insert(0, str(LAB))  # the training code lives in laboratory/
from engines.gradient_boosting.ensemble import GBPredictor  # noqa: E402

SEGMENTS = ("condo", "landed")
MODEL_FILES = {s: LAB / "models" / s / "gradient_boosting" / "final" / "model.joblib" for s in SEGMENTS}
OOF_FILES = {s: LAB / "models" / s / "gradient_boosting" / "ensemble" / "oof_predictions.csv" for s in SEGMENTS}
RANGE_COVERAGE = 0.8


def segment(property_type: str) -> str:
    return "condo" if property_type == "Condo" else "landed"


@lru_cache
def predictor(segment: str) -> GBPredictor:
    return GBPredictor.load(MODEL_FILES[segment])


@lru_cache
def _error_band(segment: str) -> tuple[float, float]:
    """10th and 90th percentile of actual / predicted over the segment's rows, each predicted out-of-fold."""
    test = pd.read_csv(OOF_FILES[segment])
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
    return predictor(segment(data["property_type"])).predict([_features(data)])[0]


def price_range(price: float, property_type: str) -> tuple[float, float]:
    low, high = _error_band(segment(property_type))
    return price * low, price * high


# ---- why this price: which inputs pushed it up or down
# Each group is a set of model inputs that belong together from a user's point of view.
GROUPS = {
    "Location": ["district", "commune"],
    "Project": ["borey_name", "in_borey"],
    "Size": ["area_m2", "area_m2_missing", "land_width_m", "land_length_m", "land_dims_missing"],
    "Bedrooms": ["bedrooms", "bedrooms_missing"],
    "Bathrooms": ["bathrooms", "bathrooms_missing"],
    "Floor level": ["floor_level", "floor_level_missing"],
    "Title deed": ["title_deed"],
    "Extras": ["has_gym", "has_lift", "has_parking", "has_pool", "has_sauna", "on_main_road"],
}


def _typical(property_type: str) -> dict:
    """A typical listing of this type: the most common district and title deed, median size and rooms, no extras."""
    same_type = listings()[listings()["property_type"] == property_type]
    row = {column: float(np.median(same_type[column])) for column in
           ["area_m2", "land_width_m", "land_length_m", "floor_level", "bedrooms", "bathrooms"]}
    row |= {"district": same_type["district"].mode()[0], "commune": "Unknown", "borey_name": "No Borey",
            "in_borey": 0, "title_deed": same_type["title_deed"].mode()[0]}
    row |= {column: 0 for column in GROUPS["Extras"] + [c for c in GROUPS["Size"] + GROUPS["Bedrooms"]
                                                      + GROUPS["Bathrooms"] + GROUPS["Floor level"] if c.endswith("missing")]}
    return row


def explain(data: dict) -> tuple[float, str, list[dict]]:
    """Shapley values of the input groups: how much each moves the price from a typical listing of the same type.

    Starting from the typical listing, the groups are switched to the user's values in every possible order and
    the price change is averaged per group, so the effects add up exactly to (estimate - typical price)."""
    from itertools import combinations
    from math import factorial

    user = _features(data)
    base = _typical(user["property_type"]) | {k: v for k, v in user.items() if k not in
                                               {c for cols in GROUPS.values() for c in cols}}
    names = [g for g in GROUPS if g != "Floor level" or user["property_type"] == "Condo"]
    if user["property_type"] == "Condo":  # condos have no plot
        base["land_width_m"] = base["land_length_m"] = 0.0

    def row(on: frozenset) -> dict:
        out = dict(base)
        for name in on:
            out |= {c: user[c] for c in GROUPS[name]}
        return out

    subsets = [frozenset(s) for r in range(len(names) + 1) for s in combinations(names, r)]
    prices = dict(zip(subsets, predictor(segment(user["property_type"])).predict([row(s) for s in subsets])))
    n = len(names)
    effects = {}
    for name in names:
        rest = [s for s in subsets if name not in s]
        effects[name] = sum(
            factorial(len(s)) * factorial(n - len(s) - 1) / factorial(n) * (prices[s | {name}] - prices[s])
            for s in rest)

    def describe(name: str) -> str:
        if name == "Location":
            return user["district"] + (f", {user['commune']}" if user["commune"] != "Unknown" else "")
        if name == "Project":
            return user["borey_name"] if user["in_borey"] else "Not in a project"
        if name == "Size":
            return f"{user['area_m2']:g} m²"
        if name in ("Bedrooms", "Bathrooms"):
            key = name.lower()
            return "Not given" if user[f"{key}_missing"] else f"{int(user[key])}"
        if name == "Floor level":
            return "Not given" if user["floor_level_missing"] else f"Floor {int(user['floor_level'])}"
        if name == "Title deed":
            return user["title_deed"]
        chosen = [label for key, label in [("has_gym", "gym"), ("has_lift", "lift"), ("has_parking", "parking"),
                                           ("has_pool", "pool"), ("has_sauna", "sauna"), ("on_main_road", "main road")]
                  if user[key]]
        return ", ".join(chosen) or "None"

    factors = sorted(({"name": n_, "value": describe(n_), "effect_usd": round(effects[n_])} for n_ in names),
                     key=lambda f: -abs(f["effect_usd"]))
    label = (f"typical {user['property_type']} ({base['district']}, {base['area_m2']:g} m², "
             f"{int(base['bedrooms'])} bed, {int(base['bathrooms'])} bath)")
    return float(prices[frozenset()]), label, factors
