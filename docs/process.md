## Model Training Process

1. Scrape data
 - Python scrapers (`laboratory/scripts/scrape/`) for 3 Cambodian listing sites: khmer24.com, realestate.com.kh, cambodiaproperty.asia.
 - Collected: location (province, district, commune, borey), property type, area / land dimensions, bedrooms, bathrooms, floor, amenities, title deed, price (USD).
 - Raw: ~13,900 listings (khmer24 7,645, realestate.com.kh 6,192, cambodiaproperty 39).

2. Consolidate the scraped data from 3 different sites
 - Mapped each site's fields into one schema → `data/consolidated/listings_consolidated.csv` (13,876 rows).
 - Unified district / commune spellings across sites, grouped property types into common classes, normalized borey names.
 - Merged size columns into one area + land width/length; split amenity lists into 0/1 flags.

3. Data Analysis, Preprocessing and Imputation
 - Notebooks: `data_analysis` (explore), `filter_data` (remove outliers/duplicates), `feature_analysis` (feature vs price), `feature_ablation` (test a feature by removing it).
 - Data issues: 22% of rows were duplicates with different prices (test leak), 157 price/m² outliers, 38 prices under $15k (deposits/rent), only 16 Land rows.
 - Cleaning: filter + dedupe took 12,280 → 10,299 rows (`data_filtered.csv`). 7 types (Condo 3,864, Villa 2,049, Flat 1,379, House 1,237, Shophouse 1,055, Twin Villa 402, Link House 313); 95% Phnom Penh; median price $168.5k.
   - Area recovery: for 453 non-condo rows with a missing area but known land width × length, area = width × length (for non-condos `area_m2` is land area). Improved R² and MAE on 5/5 seeds.
   - Sanity rules (dropped): area below a per-type minimum (Condo/Flat 25 m², House/Shophouse/Link House 30 m², Villa/Twin Villa 50 m²), under 10 m² per bedroom, over 12 bedrooms, bathrooms > bedrooms + 2. NN MdAPE −0.7 pts, better on 5/5 seeds.
   - Price/m² outliers: robust z-score (MAD) within each type, cut at 3.5. A tighter cut (2.5) looked better but gave no gain once the test rows were held fixed, so it was rejected.
   - Rejected: extra features parsed from the raw listing text (no gain).
   - Rule for every change: compare on the same test rows, paired per split; keep only if better on most splits.
 - Imputation: area 19%, bedrooms 22%, bathrooms 37% missing. Imputed by type, with `*_missing` flags kept (they carry signal).
 - Features: area dominates (~60% of log-price variance), then location (commune, district, type). Amenity flags weak.
 - Ablation: correlation misled. Dropping "redundant-looking" features made the model worse. Keep the full feature set; row cleaning matters more than feature selection.

4. Train on neural network
 - MLP (PyTorch): embeddings for categoricals (type, district, commune, borey, title deed) + dense numeric branch → 256-128-64 layers, BatchNorm, dropout 0.25.
 - Target = log price (prices span $15k–$15M). Huber loss, AdamW, early stopping on validation.
 - Evaluation: stratified 5-fold cross-validation by type (`engines/common.py`). Each fold is the test set once; the model trains on the other 4 folds, with 10% of them held out as validation for early stopping. Every listing is scored exactly once by a model that never saw it.
 - Reported: score over all 10,299 out-of-fold predictions ± std over the 5 folds. (Before: 5 random 70/10/20 splits by seed, which overlapped and left some rows never tested.)
 - Result on data_filtered: MdAPE 23.0%, RMSE(log) 0.425, R² 0.783, MAE $112.5k (`models/neural_network/filtered`).

5. Train on other models (baselines)
 - Same data, same 5 folds, same metrics as the NN.
 - Median price-per-m² by location/type (no learning): MdAPE 27.8%.
 - Linear regression: 26.8%.
 - Ridge regression: 26.5%.
 - Dropped variants (gained under 1 pt, not worth the extra runs): type × numeric interaction columns for linear/ridge (26.2%), other group-size cut-offs for the median baseline (27.7–28.2%).

6. Train gradient boosting (`engines/gradient_boosting/gradient_boosting.ipynb`)
 - sklearn `HistGradientBoostingRegressor` on log price, same features; categoricals split natively (codes for values seen ≥ 3 times in train, max 250 per column).
 - Noise reduction: one model depends on its random seed, so the run averages 10 models (in log space): 5 × absolute-error loss (fits the median, robust to odd listings) + 5 × squared-error loss with bigger trees (127 leaves). `max_features=0.5` makes the copies differ. All early-stop on validation; settings picked on validation MdAPE.
 - Each part tested on the old 5 seed splits (test MdAPE): single model 21.9% → tuned 21.4% → averaged abs + sq 21.0%.
 - Rejected: location price/m² (target-encoded) features (worse, 22.3%); blending in the NN (no MdAPE gain).
 - Result (5-fold): MdAPE 21.0%, RMSE(log) 0.414, R² 0.762, MAE $107.4k. Beats the NN on MdAPE, RMSE(log) and MAE in 5/5 folds.

7. Evaluate the model to pick the champion model
 - `evaluate/compare_models.ipynb`: compares runs on identical test rows only (paired per fold), plus error by type, by price decile, by district, and bias.
 - Metrics: MdAPE (typical % error), RMSE on log price, R², MAE.
 - Champion: gradient boosting ensemble. Beats the NN by 1.9 ± 0.8 pts MdAPE (paired per fold) and every baseline by 5+ pts.
 - The NN has a slightly higher R² (0.783 vs 0.762). R² is in dollars, so a few very expensive listings dominate it; GB still wins on R² in 4 of 5 folds and loses on one. MdAPE and RMSE(log) measure the typical % miss, which is what a valuation needs.

   5-fold CV: score over all out-of-fold predictions (± std over folds)

   | Model | MdAPE | RMSE (log) | R² | MAE |
   |---|---|---|---|---|
   | Gradient boosting ensemble | 21.0% ± 1.0 | 0.414 ± 0.010 | 0.762 | $107k |
   | Neural network | 23.0% ± 0.6 | 0.425 ± 0.014 | 0.783 | $113k |
   | Ridge regression | 26.5% ± 0.7 | 0.474 ± 0.011 | 0.710 | $131k |
   | Linear regression | 26.8% ± 0.8 | 0.476 ± 0.011 | 0.708 | $131k |
   | Median price/m² | 27.8% ± 0.5 | 0.523 ± 0.013 | 0.688 | $136k |

 - Targets (none met yet): MdAPE ≤ 20% (21.0%), within ±20% ≥ 50% (48.0%), off by ×1.5+ ≤ 10% (25.1%).
 - 80% of actual prices fall within ×0.64–×1.61 of the estimate (all 10,299 out-of-fold predictions).
 - Noise floor: identical listings differ by 13.5% MdAPE, so no model can get much lower. Champion is 1.6× that floor. The ×1.5+ target looks out of reach with these features.
 - By type: Twin Villa 11%, Link House 17% (best); House 34%, Shophouse 26%, Flat 26% (worst). The House listings don't carry enough detail to price them well.
 - Weak districts: Siem Reap 33%, Ta Khmau 33%, Akreiy Ksatr 30%, 7 Makara 28%; few rows outside Phnom Penh.
 - Next: the app's inference still loads the NN, so the gradient boosting model has to be wired in.

8. v2 data (Phnom Penh only)
 - `data/v2/eda.ipynb`: fresh cleaning pass restricted to Phnom Penh → `data/v2/data_v2.csv` (11,586 rows). Separate floor and land areas, storeys, unit floor, in_borey.
 - Missing values imputed per fold (train-fold median by type + `_missing` flags) via `configs/v2_config.yml`; all engines retrained into `models/v2/`.
 - Out-of-fold MdAPE v1 → v2: GB 21.0 → 20.7% (fold std 1.0 → 0.5), NN 23.0 → 22.5%, median 27.8 → 28.6%, linear/ridge ~26.7 → ~31%. House and Shophouse improve most.
 - R² falls (GB 0.76 → 0.56) because PP-only prices vary less; compare on MdAPE. Rows differ between v1 and v2, so this is a dataset comparison, not paired.
 - Noise floor on v2: near-duplicate listings disagree by 17.1% MdAPE.
 - Server still serves the v1 NN; v2 inference needs the same imputation before it can be served.
 - Dropped: on the same Phnom Penh rows v1 GB scores 20.2% vs v2 20.7% (a tie), so v2 adds nothing. v2 data, EDA, models and config were removed; v1 stays the dataset.
