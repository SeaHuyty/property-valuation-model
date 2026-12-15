# Config switching and per-fold imputation

- **Date:** 2026-12-14 22:31
- **Commit:** `4c46cb9`
- **Author:** SeaHuyty

## What
- `engines/common.py`: `load_config(path)` takes a path, else `$LAB_CONFIG`, else the default config. Relative paths resolve against `laboratory/`.
- `fold_splits` imputes per fold when the config has an `impute` block: missing values get the train-fold median by group (then 0), plus a `{col}_missing` flag. No test-fold leak.
- The 4 engine notebooks write to `cfg["models_dir"]` (default `models`), so a v2 run goes to `models/v2/`.
- `configs/v2_config.yml`: v2 data, 5 folds, seed 42, imputation by property type, v2 feature set.

## How to run on v2
- Notebooks: set `LAB_CONFIG=configs/v2_config.yml` before starting.
- NN: `python -m engines.neural_network.train --config configs/v2_config.yml`

## Files
- `laboratory/engines/common.py`, `laboratory/engines/*/*.ipynb`, `laboratory/configs/v2_config.yml`
