import sys
from functools import lru_cache

import numpy as np
import pandas as pd

from app.database import LAB, listings

sys.path.insert(0, str(LAB))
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
    test = pd.read_csv(OOF_FILES[segment])
    low, high = (test["actual"] / test["predicted"]).quantile([0.1, 0.9])
    return float(low), float(high)


_SIZE_LEVELS = [("property_type", "district", "_area_q"), ("property_type", "_area_q"), ("property_type",)]
FILL_LEVELS = {
    "bedrooms": _SIZE_LEVELS,
    "bathrooms": [("property_type", "_bed"), ("property_type",)],
    "land_width_m": _SIZE_LEVELS,
    "land_length_m": _SIZE_LEVELS,
    "floor_level": [("district",), ()],
}
MISSING_FLAG = {"bedrooms": "bedrooms_missing", "bathrooms": "bathrooms_missing", "floor_level": "floor_level_missing",
                "land_width_m": "land_dims_missing", "land_length_m": "land_dims_missing"}
INTEGER = {"bedrooms", "bathrooms", "floor_level"}


@lru_cache
def _area_edges(property_type: str) -> tuple[float, ...]:
    areas = listings().loc[listings()["property_type"] == property_type, "area_m2"]
    return tuple(areas.quantile([0.25, 0.5, 0.75]))


def _area_quartile(property_type: str, area: float) -> int:
    return int(np.searchsorted(_area_edges(property_type), area, side="right"))


@lru_cache
def _medians(column: str, keys: tuple[str, ...]) -> dict:
    d = listings()
    d = d[d[MISSING_FLAG[column]] == 0]
    if column == "floor_level":
        d = d[d["property_type"] == "Condo"]
    if not keys:
        return {(): float(d[column].median())}
    d = d.assign(_bed=d["bedrooms"].clip(upper=6),
                 _area_q=[_area_quartile(t, a) for t, a in zip(d["property_type"], d["area_m2"])])
    medians = d.groupby(list(keys))[column].median()
    return {(k if isinstance(k, tuple) else (k,)): float(v) for k, v in medians.items()}


def _group_median(column: str, row: dict) -> float:
    for keys in FILL_LEVELS[column]:
        value = _medians(column, keys).get(tuple(row[k] for k in keys))
        if value is not None:
            return float(round(value)) if column in INTEGER else value
    raise ValueError(f"No value to fill {column}")


def _features(data: dict) -> dict:
    row = dict(data)
    is_condo = row["property_type"] == "Condo"
    row["_area_q"] = _area_quartile(row["property_type"], row["area_m2"])

    def fill(column: str) -> bool:
        if row[column] is not None:
            return False
        row[column] = _group_median(column, row)
        return True

    row["area_m2_missing"] = 0
    row["bedrooms_missing"] = int(fill("bedrooms"))
    row["_bed"] = min(row["bedrooms"], 6)
    row["bathrooms_missing"] = int(fill("bathrooms"))

    if is_condo:
        row["land_width_m"] = row["land_length_m"] = 0.0
        row["land_dims_missing"] = 0
        row["floor_level_missing"] = int(fill("floor_level"))
    else:
        row["floor_level"] = 0
        row["floor_level_missing"] = 0
        width, length = row["land_width_m"], row["land_length_m"]
        if (width is None) != (length is None):
            if width is None:
                row["land_width_m"] = round(row["area_m2"] / length, 2)
            else:
                row["land_length_m"] = round(row["area_m2"] / width, 2)
            row["land_dims_missing"] = 0
        else:
            row["land_dims_missing"] = int(fill("land_width_m") | fill("land_length_m"))

    del row["_area_q"], row["_bed"]
    row["in_borey"] = int(row["borey_name"] != "No Borey")
    return {key: int(value) if isinstance(value, bool) else value for key, value in row.items()}


def predict_price(data: dict) -> float:
    return predictor(segment(data["property_type"])).predict([_features(data)])[0]


def price_range(price: float, property_type: str) -> tuple[float, float]:
    low, high = _error_band(segment(property_type))
    return price * low, price * high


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
    same_type = listings()[listings()["property_type"] == property_type]
    row = {column: float(np.median(same_type[column])) for column in
           ["area_m2", "land_width_m", "land_length_m", "floor_level", "bedrooms", "bathrooms"]}
    row |= {"district": same_type["district"].mode()[0], "commune": "Unknown", "borey_name": "No Borey",
            "in_borey": 0, "title_deed": same_type["title_deed"].mode()[0]}
    row |= {column: 0 for column in GROUPS["Extras"] + [c for c in GROUPS["Size"] + GROUPS["Bedrooms"]
                                                      + GROUPS["Bathrooms"] + GROUPS["Floor level"] if c.endswith("missing")]}
    return row


def explain(data: dict) -> tuple[float, str, list[dict]]:
    from itertools import combinations
    from math import factorial

    user = _features(data)
    base = _typical(user["property_type"]) | {k: v for k, v in user.items() if k not in
                                               {c for cols in GROUPS.values() for c in cols}}
    names = [g for g in GROUPS if g != "Floor level" or user["property_type"] == "Condo"]
    if user["property_type"] == "Condo":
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
