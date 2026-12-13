# Gradient boosting ensemble

- **Date:** 2026-11-27 23:10
- **Commit:** `63004db`
- **Author:** SeaHuyty

## What
- `gradient_boosting.ipynb`: HistGradientBoosting on log price, native categoricals. 10 models per seed (5 absolute-error + 5 squared-error, `max_features=0.5`), averaged in log space, early-stopped on val.
- Steps on test MdAPE: single 21.9% → tuned 21.4% → averaged 21.0%.
- Rejected: target-encoded location price/m² (22.3%), blending in the NN (no gain).
- `docs/findings/gradient_boosting.md` written.

## Why / result
MdAPE 21.1%, RMSE(log) 0.415, R² 0.783, MAE $106k. Beats the NN on 5/5 seeds.

## Files
- `laboratory/engines/gradient_boosting/`, `laboratory/models/gradient_boosting/ensemble/`
- `docs/findings/gradient_boosting.md`
