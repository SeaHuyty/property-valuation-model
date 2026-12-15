# Switch from 5 seeds to 5-fold CV

- **Date:** 2026-12-13 13:05
- **Commit:** `9f0f639` (closes #1, #2)
- **Author:** SeaHuyty

## What
- `engines/common.py`: stratified 5-fold split by property type replaces 5 random 70/10/20 seed splits. Each row is tested exactly once; 10% of the training folds is held out for early stopping.
- All engines (median, linear, ridge, GB, NN) and `compare_models.ipynb` rerun on the folds. Notes 19–22 renamed and filled in.

## Result (out-of-fold, ± std over folds)
| Model | MdAPE | RMSE (log) | R² |
|---|---|---|---|
| Gradient boosting ensemble | 21.0% ± 1.0 | 0.414 | 0.762 |
| Neural network | 23.0% ± 0.6 | 0.425 | 0.783 |
| Ridge | 26.5% ± 0.7 | 0.474 | 0.710 |
| Linear | 26.8% ± 0.8 | 0.476 | 0.708 |
| Median price/m² | 27.8% ± 0.5 | 0.523 | 0.688 |

## Files
- `laboratory/engines/`, `laboratory/evaluate/compare_models.ipynb`, `laboratory/models/`, `docs/process.md`
