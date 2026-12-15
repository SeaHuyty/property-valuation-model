# v2 Phnom Penh dataset and retrained models

- **Date:** 2026-12-14 22:31
- **Commit:** `b27c875`
- **Author:** SeaHuyty

## What
- `data/v2/eda.ipynb`: new cleaning pass, Phnom Penh only. Exports `data/v2/data_v2.csv` (11,586 rows × 17 columns: price, type, type group, district, commune, title deed, in_borey, floor/land area, beds, baths, storeys, unit floor).
- All 5 engines retrained on v2 with `configs/v2_config.yml` → `models/v2/`. v1 models untouched.
- Tried then reverted (not in this commit): grouped CV on near-duplicates (~1 pt worse, more honest), condo-only rule, per-segment price bands on the server.

## Result (out-of-fold MdAPE, v1 → v2)
| Model | v1 | v2 | R² v1 → v2 |
|---|---|---|---|
| Gradient boosting ensemble | 21.0% ± 1.0 | 20.7% ± 0.5 | 0.762 → 0.556 |
| Neural network | 23.0% | 22.5% | 0.783 → 0.563 |
| Ridge | 26.5% | 31.0% | 0.710 → 0.312 |
| Linear | 26.8% | 31.1% | 0.708 → 0.313 |
| Median price/m² | 27.8% | 28.6% | 0.688 → 0.537 |

- GB by type: House 33.8 → 31.2%, Shophouse 26.2 → 23.8%, Link House 16.8 → 15.9%; Condo 18.9 → 19.5%.
- R² drop is expected: Phnom Penh only has a narrower price spread. MdAPE is the fair metric.
- Linear/ridge worse: imputed sizes + many missing flags hurt linear fits; trees cope.
- Not a same-rows comparison (v1 10,299 all-province rows vs v2 11,586 PP rows).
- Near-duplicate listings disagree by 17.1% MdAPE (noise floor on v2); GB scores 19.3% on those rows.

## Open
- v2 NN `inference.py` does not impute like training, so v2 is not servable yet. Server stays on v1 NN.
- Cheap end (< $30k) is over-predicted.

## Files
- `laboratory/data/v2/`, `laboratory/models/v2/`
