# CatBoost added to the benchmark

- **Date:** 2026-12-18
- **Commit:** (fill in after committing)
- **Author:** ChethaNavid

## What
- `laboratory/engines/catboost/catboost.ipynb`: CatBoost on log price, same features, folds and metrics as every
  other engine (`run_cv` in `engines/common.py`). Categoricals are passed as text and encoded by CatBoost
  itself (ordered target statistics). One model per fold, early-stopped on val (200 trees patience).
- Settings picked on **validation** MdAPE only (mean over 5 folds), test rows untouched:

  | Candidate | Condo val | Landed val |
  |---|---|---|
  | RMSE loss, depth 6 | 19.67% | 24.09% |
  | **MAE loss, depth 6** | **19.47%** | **23.50%** |
  | RMSE loss, depth 6, `l2_leaf_reg=10` | 20.79% | 24.25% |

- Ran per segment; executed copies in `models/<segment>/catboost/catboost.ipynb`.
- README results table: corrected to pooled out-of-fold scores (it showed training-set numbers for gradient
  boosting and the neural network) and given a CatBoost row; it also now says the app serves gradient boosting
  and gives the per-segment NN commands.

## Why / result
CatBoost targets this data's hardest columns (many-valued categoricals: borey, commune), and the README listed it
as a planned benchmark. Out-of-fold, all 9,742 rows:

| | MdAPE | RMSE log | R² | MAE |
|---|---|---|---|---|
| Gradient boosting | 20.8% | 0.405 | 0.772 | $108k |
| **CatBoost** | **21.3%** | **0.410** | **0.757** | **$112k** |
| Neural network | 22.4% | 0.422 | 0.775 | $116k |

- Second place. Beats the NN on MdAPE in 5/5 folds (by 0.5–1.4 pts).
- Condo: 19.5% vs GB 19.7%, CatBoost better in 3/5 folds, a tie.
- Landed: 22.7% vs GB 21.6%, GB better in 5/5 folds (by 0.4–1.5 pts). Gradient boosting stays champion.
- Averaging CatBoost with GB in log space gives 20.7% (−0.1 pt): not worth a second model in the app.

## Files
- `laboratory/engines/catboost/catboost.ipynb`
- `laboratory/models/condo/catboost/`, `laboratory/models/landed/catboost/`
- `laboratory/requirements.txt`, `README.md`
