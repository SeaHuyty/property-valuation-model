"""Gradient-boosting ensemble: feature prep, model settings and the saved predictor.

Shared by engines/gradient_boosting/gradient_boosting.ipynb (CV runs) and train.py (final model on all rows),
so both build the exact same features. The server loads a saved GBPredictor with GBPredictor.load(path).
"""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

MIN_COUNT, MAX_CODES = 3, 250  # categories seen < 3 times become missing; sklearn allows <= 255 codes
BAGS = 5
VARIANTS = {
    "abs": dict(loss="absolute_error", learning_rate=0.05, max_leaf_nodes=63, min_samples_leaf=10),
    "sq": dict(loss="squared_error", learning_rate=0.03, max_leaf_nodes=127, min_samples_leaf=5),
}
COMMON = dict(l2_regularization=1.0, max_features=0.5, max_iter=4000, early_stopping=True, n_iter_no_change=100)


def cat_values(df, c):
    s = df[c].astype("string").fillna("Unknown").str.strip()
    return df["district"].astype("string").fillna("Unknown").str.strip() + "|" + s if c == "commune" else s


def fit_codes(train, categorical):
    """category -> code per column, from train only."""
    codes = {}
    for c in categorical:
        vc = cat_values(train, c).value_counts()
        codes[c] = {v: i for i, v in enumerate(vc[vc >= MIN_COUNT].index[:MAX_CODES])}
    return codes


def prep(df, codes, fc):
    """Model matrix: categoricals as integer codes (unseen -> NaN), numeric and binary columns as is."""
    x = {c: cat_values(df, c).map(codes[c]).astype(float) for c in fc["categorical"]}
    x |= {c: pd.to_numeric(df[c], errors="coerce").astype(float) for c in fc["numeric"] + fc["binary"]}
    return pd.DataFrame(x, index=df.index)


def new_model(variant, fc, seed, **overrides):
    is_cat = [c in fc["categorical"] for c in fc["categorical"] + fc["numeric"] + fc["binary"]]
    return HistGradientBoostingRegressor(categorical_features=is_cat, random_state=seed,
                                         **(VARIANTS[variant] | COMMON | overrides))


def model_plan(seed):
    """(variant, random_state) of every model in the ensemble."""
    return [(v, seed * 100 + b) for v in VARIANTS for b in range(BAGS)]


class GBPredictor:
    """A fitted ensemble: mean log price of its models, returned as USD."""

    def __init__(self, fc, codes, models, config=None):
        self.fc, self.codes, self.models, self.config = fc, codes, models, config or {}

    def predict_log(self, df: pd.DataFrame) -> np.ndarray:
        x = prep(df, self.codes, self.fc)
        return np.mean([m.predict(x) for m in self.models], axis=0)

    def predict(self, rows) -> list[float]:
        """rows: list of dicts (or a DataFrame) with the config's feature columns. Returns USD prices."""
        df = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
        return np.exp(self.predict_log(df)).tolist()

    def save(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path)

    @staticmethod
    def load(path) -> "GBPredictor":
        return joblib.load(path)
