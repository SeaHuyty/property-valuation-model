"""Train the final gradient-boosting ensemble of a segment on ALL its rows and save it for serving.

Usage (from laboratory/):
    python -m engines.gradient_boosting.train --config configs/condo_config.yml
    python -m engines.gradient_boosting.train --config configs/landed_config.yml

CV (gradient_boosting.ipynb) measures how good the recipe is; this script fits the recipe once more on every
row, since a model that has seen more listings is the better one to serve. Two steps per model:
  1. hold out val_size of the rows (stratified by property_type) and early-stop on them, as in CV,
     to find the number of trees (the last n_iter_no_change trees didn't help, so they are dropped);
  2. refit on all rows with that many trees and no early stopping.

Writes <models_dir>/gradient_boosting/final/:
    model.joblib   GBPredictor (engines/gradient_boosting/ensemble.py)
    info.json      rows, trees per model, config
The price-range error band comes from the CV run's oof_predictions.csv in <models_dir>/gradient_boosting/ensemble/.
"""
from __future__ import annotations

import argparse
import json

import numpy as np
from sklearn.model_selection import train_test_split

from engines.common import LAB, load_config, load_data
from engines.gradient_boosting.ensemble import COMMON, GBPredictor, fit_codes, model_plan, new_model, prep


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/condo_config.yml")
    args = ap.parse_args()
    cfg = load_config(args.config)
    dc, fc = cfg["data"], cfg["features"]

    d = load_data(dc["path"])
    if dc.get("types"):
        d = d[d["property_type"].isin(dc["types"])].reset_index(drop=True)
    y = np.log(d[dc["target"]])

    tr, va = train_test_split(d, test_size=dc["val_size"], random_state=dc["seed"], stratify=d["property_type"])
    codes_tr = fit_codes(tr, fc["categorical"])
    xt, xv = prep(tr, codes_tr, fc), prep(va, codes_tr, fc)

    codes = fit_codes(d, fc["categorical"])
    x = prep(d, codes, fc)
    models, trees = [], []
    for variant, seed in model_plan(dc["seed"]):
        probe = new_model(variant, fc, seed).fit(xt, y[tr.index], X_val=xv, y_val=y[va.index])
        n = max(probe.n_iter_ - COMMON["n_iter_no_change"], 50)
        models.append(new_model(variant, fc, seed, max_iter=n, early_stopping=False).fit(x, y))
        trees.append(n)
        print(f"{variant} seed {seed}: {n} trees")

    out = LAB / cfg.get("models_dir", "models") / "gradient_boosting" / "final"
    GBPredictor(fc, codes, models, cfg).save(out / "model.joblib")
    json.dump({"rows": len(d), "types": sorted(d["property_type"].unique()), "trees": trees, "config": cfg},
              open(out / "info.json", "w"), indent=2)
    print(f"{len(d)} rows -> {out}")


if __name__ == "__main__":
    main()
