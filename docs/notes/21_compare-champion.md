# Compare on filtered data, GB champion

- **Date:** 2026-11-27 23:10
- **Commit:** `14fccbb`
- **Author:** SeaHuyty

## What
- `compare_models.ipynb` rerun on filtered-data runs only, paired per seed on the same test rows.

## Result (test, mean of 5 seeds)
| Model | MdAPE | RMSE (log) | R² | MAE |
|---|---|---|---|---|
| Gradient boosting ensemble | 21.1% | 0.415 | 0.783 | $106k |
| Neural network | 23.0% | 0.426 | 0.765 | $112k |
| Ridge + interactions | 26.1% | 0.465 | 0.725 | $124k |
| Linear + interactions | 26.1% | 0.466 | 0.727 | $123k |
| Median price/m² | 28.0% | 0.520 | 0.675 | $135k |

Champion: gradient boosting. Targets not met yet (MdAPE ≤ 20%). Noise floor 13.5%. Worst types: House 34%, Flat 26%, Shophouse 26%.

## Files
- `laboratory/evaluate/compare_models.ipynb`
