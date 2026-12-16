"""Data split and metrics shared by the neural network and the baselines,
so every model is scored on the same held-out rows.

Evaluation is stratified k-fold cross-validation: the rows are cut into `folds` parts (stratified by
property_type); each fold is the test set once while the model trains on the rest, so every listing is
scored exactly once, by a model that never saw it. Per-fold scores give mean +- std; the pooled
out-of-fold predictions give one score over all rows.

A config can set `data.types` (a list of property types) to train a segment model on those rows only,
e.g. configs/condo_config.yml and configs/landed_config.yml. Row ids still refer to the full CSV."""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from sklearn.model_selection import StratifiedKFold, train_test_split

LAB = Path(__file__).resolve().parents[1]


def load_data(path) -> pd.DataFrame:
    path = Path(path)
    return pd.read_csv(path if path.is_absolute() else LAB / path, encoding="utf-8-sig", low_memory=False)


def load_splits(path, fold=0, folds=5, val_size=0.1, seed=42, types=None):
    """Return train, val, test DataFrames for one fold of stratified k-fold CV (by property_type).
    `types`: keep only these property types (a segment model); row ids still index the full CSV."""
    d = load_data(path).reset_index(names="row")
    if types:
        d = d[d["property_type"].isin(types)].reset_index(drop=True)
    kf = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
    train_idx, test_idx = list(kf.split(d, d["property_type"]))[fold]
    train, test = d.iloc[train_idx], d.iloc[test_idx]
    train, val = train_test_split(train, test_size=val_size, random_state=seed + fold, stratify=train["property_type"])
    return train.reset_index(drop=True), val.reset_index(drop=True), test.reset_index(drop=True)


def cv_folds(cfg) -> list[int]:
    return list(range(cfg["data"]["folds"]))


def fold_splits(cfg, fold):
    """load_splits with the config's data settings, then fold-level imputation if the config asks for it."""
    dc = cfg["data"]
    splits = load_splits(dc["path"], fold, dc["folds"], dc["val_size"], dc["seed"], dc.get("types"))
    if dc.get("impute"):
        splits = impute(*splits, cols=dc["impute"], by=dc["impute_by"])
    return splits


def impute(train, *others, cols, by):
    """Fill NaN with the training split's median for the row's `by` group (0 when the group never has
    the value, e.g. land area for condos) and add a <col>_missing flag. Medians come from train only,
    so val / test rows never leak into them. For data files that keep NaN (set `impute` in the
    config's data block); the current data files were imputed before splitting."""
    med = train.groupby(by)[cols].median()
    out = []
    for df in (train, *others):
        df = df.copy()
        for c in cols:
            missing = df[c].isna()
            df[f"{c}_missing"] = missing.astype(int)
            df[c] = df[c].fillna(df[by].map(med[c])).fillna(0.0)
        out.append(df)
    return tuple(out)


def cv_id(cfg) -> dict:
    """What makes two runs comparable: same data file, same rows, same folds."""
    dc = cfg["data"]
    cv = {"path": dc["path"], "folds": dc["folds"], "seed": dc["seed"]}
    if dc.get("types"):
        cv["types"] = sorted(dc["types"])
    return cv


def regression_metrics(y_true, y_pred) -> dict:
    """Metrics in USD (RMSE, MAE, R2, MAPE) plus RMSE on log price."""
    y, p = np.asarray(y_true, float), np.asarray(y_pred, float)
    err = p - y
    return {
        "rmse": float(np.sqrt(np.mean(err ** 2))),
        "mae": float(np.mean(np.abs(err))),
        "r2": float(1 - np.sum(err ** 2) / np.sum((y - y.mean()) ** 2)),
        "mape": float(np.mean(np.abs(err) / y) * 100),
        "median_ape": float(np.median(np.abs(err) / y) * 100),
        "rmse_log": float(np.sqrt(np.mean((np.log(p) - np.log(y)) ** 2))),
    }

METRICS = ["rmse", "mae", "r2", "mape", "median_ape", "rmse_log"]


def evaluate(df, price, target="price_usd") -> dict:
    """regression_metrics overall and per property type (types with >= 10 rows)."""
    price = np.asarray(price, float)
    out = {"overall": regression_metrics(df[target], price)}
    for t, idx in df.groupby("property_type").groups.items():
        if len(idx) >= 10:
            out[t] = regression_metrics(df.loc[idx, target], price[idx]) | {"n": len(idx)}
    return out


def summarize(cv, runs, oof=None, target="price_usd") -> dict:
    """mean / std / per-fold values for every split x group x metric, plus metrics of the pooled
    out-of-fold test predictions (`oof`: every row once) under "oof"."""
    summary = {"cv": cv}
    for split in ("train", "val", "test"):
        groups = sorted(set().union(*(r[split].keys() for r in runs)))
        summary[split] = {}
        for g in groups:
            rows = [r[split][g] for r in runs if g in r[split]]
            summary[split][g] = {k: {"mean": float(np.mean(v)), "std": float(np.std(v, ddof=1)) if len(v) > 1 else 0.0,
                                     "values": v}
                                 for k in METRICS for v in [[row[k] for row in rows]]}
    if oof is not None:
        summary["oof"] = evaluate(oof.rename(columns={"actual": target}), oof["predicted"], target)
    return summary


def save_cv(out, cv, runs, preds, target="price_usd") -> dict:
    """Write <out>/summary.json and <out>/oof_predictions.csv (all folds' test rows, in CSV order)."""
    oof = pd.concat(preds).sort_values("row").reset_index(drop=True)
    oof.to_csv(Path(out) / "oof_predictions.csv", index=False)
    summary = summarize(cv, runs, oof, target)
    json.dump(summary, open(Path(out) / "summary.json", "w"), indent=2)
    return summary


def test_predictions(test, price, target="price_usd", fold=None) -> pd.DataFrame:
    preds = test[["row", "property_type", "district", target]].rename(columns={target: "actual"})
    preds["predicted"] = np.asarray(price, float)
    if fold is not None:
        preds.insert(0, "fold", fold)
    return preds


# ---- shared driver for the notebook baselines (engines/median_baseline, linear_regression, ridge_regression)
CONFIG = LAB / "configs" / "condo_config.yml"  # default segment; set LAB_CONFIG=configs/landed_config.yml for landed
LOG_CLIP = (np.log(1_000), np.log(100_000_000))       # keeps a wild extrapolation from overflowing exp()


def load_config(path=None) -> dict:
    """The given config, else $LAB_CONFIG (e.g. configs/my_config.yml, relative to laboratory/), else CONFIG."""
    path = Path(path or os.environ.get("LAB_CONFIG") or CONFIG)
    return yaml.safe_load(open(path if path.is_absolute() else LAB / path, encoding="utf-8"))


def run_cv(fit, cfg, out, verbose=True):
    """Fit and score a baseline on every CV fold, save it like the NN does.

    fit(train, val, cfg) -> predict, where predict(df) returns log price (folds run in order 0..k-1).
    Writes <out>/fold_<k>/{metrics.json, test_predictions.csv}, the first fold's metrics.json again in <out>/
    (marks the run folder), <out>/oof_predictions.csv and <out>/summary.json.
    Returns (summary, [predict per fold]).
    """
    dc = cfg["data"]
    out = Path(out)
    runs, fitted, preds = [], [], []
    for fold in cv_folds(cfg):
        train, val, test = fold_splits(cfg, fold)
        predict = fit(train, val, cfg)
        price = lambda df: np.exp(np.clip(predict(df), *LOG_CLIP))
        metrics = {s: evaluate(df, price(df), dc["target"]) for s, df in (("train", train), ("val", val), ("test", test))}
        p = test_predictions(test, price(test), dc["target"], fold)
        folder = out / f"fold_{fold}"
        folder.mkdir(parents=True, exist_ok=True)
        json.dump(metrics, open(folder / "metrics.json", "w"), indent=2)
        p.to_csv(folder / "test_predictions.csv", index=False)
        if fold == 0:
            json.dump(metrics, open(out / "metrics.json", "w"), indent=2)
        runs.append(metrics)
        fitted.append(predict)
        preds.append(p)
        if verbose:
            o = metrics["test"]["overall"]
            print(f"[fold {fold}] test MdAPE {o['median_ape']:.1f}%  RMSE log {o['rmse_log']:.3f}  R2 {o['r2']:.3f}")
    summary = save_cv(out, cv_id(cfg), runs, preds, dc["target"])
    if verbose:
        o = summary["oof"]["overall"]
        print(f"[all rows, out-of-fold] MdAPE {o['median_ape']:.1f}%  RMSE log {o['rmse_log']:.3f}  R2 {o['r2']:.3f}")
    return summary, fitted


def compare_table(cfg, models_dir=LAB / "models"):
    """Out-of-fold scores (all rows) and per-fold test std of every run under models/ made with the same
    CV folds as `cfg`, best MdAPE first."""
    rows = {}
    for f in sorted(Path(models_dir).rglob("summary.json")):
        s = json.load(open(f))
        if s.get("cv") != cv_id(cfg) or "oof" not in s:
            continue  # other folds = other test rows, not comparable
        o, t = s["oof"]["overall"], s["test"]["overall"]
        pm = lambda k, fmt: f"{o[k]:{fmt}} ± {t[k]['std']:{fmt}}"
        rows[f.parent.relative_to(models_dir).as_posix()] = {
            "MdAPE %": pm("median_ape", ".1f"), "RMSE log": pm("rmse_log", ".3f"), "R²": pm("r2", ".3f"),
            "MAE $": pm("mae", ",.0f"), "_k": o["median_ape"]}
    return pd.DataFrame(rows).T.sort_values("_k").drop(columns="_k")
