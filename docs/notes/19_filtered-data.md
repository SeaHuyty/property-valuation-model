# Filtered dataset, NN and baselines retrained

- **Date:** 2026-11-27 23:10
- **Commit:** `76cd29f`
- **Author:** SeaHuyty

## What
- `filter_data.ipynb`: removed duplicates with different prices (22% of rows, a test leak), 157 price/m² outliers (robust z-score within type, cut 3.5), 38 prices under $15k, the 16 Land rows. Sanity rules on area, bedrooms, bathrooms. 12,280 → 10,299 rows (`data/clean/data_filtered.csv`).
- Area recovery: 453 non-condo rows got area = land width × length.
- Rejected: features parsed from raw listing text (no gain), tighter outlier cut 2.5 (no gain on fixed test rows).
- Config now points to `data_filtered.csv`. NN retrained (`models/neural_network/filtered/`), median / linear / ridge rerun on the same seeds.

## Why / result
Cleaner rows, no duplicate leak. NN on filtered data: MdAPE 23.0%, RMSE(log) 0.426, R² 0.765, MAE $112k. Baselines: median 28.0%, linear + interactions 26.1%, ridge + interactions 26.1%.

## Files
- `laboratory/data/analysis/filter_data.ipynb`, `laboratory/data/clean/data_filtered.csv`
- `laboratory/configs/neural_network_config.yml`
- `laboratory/engines/{median_baseline,linear_regression,ridge_regression}/`, `laboratory/models/...`
