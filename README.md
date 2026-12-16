# Property Valuation: Phnom Penh

A machine learning project that estimates the asking price of a property in Phnom Penh. You enter the
location, type and size (and optionally upload a photo); the web app returns a price, a likely range, the
factors behind it, and similar real listings with photos.

Final project for the Machine Learning course (CADT, Year 4).

## What it does

- **Price estimate** with an 80% range (from the model's out-of-fold errors) and the main factors that push
  the price up or down compared with a typical listing of the same type.
- **Similar listings** from the dataset, with photos and links to the original listing.
- **Photo upload:** guesses the property type from the photo (Villa, Twin Villa, House, ...) and shows
  listings whose photos look alike. A photo can't show the location or exact size, so those are still
  entered by hand.
- **Map and grid views** of typical prices per district.

## Project layout

| Folder | Contents |
|---|---|
| `laboratory/` | Everything machine learning: scrapers, cleaning scripts, data, model code, saved models, evaluation notebooks |
| `server/` | FastAPI backend (`/api/predict`, `/api/comparables`, `/api/analyze-image`, `/api/options`) |
| `web/` | Vue 3 + Vite + Tailwind frontend (Leaflet map) |
| `docs/` | Methodology, dataset description, findings and a work log (`docs/notes/`) |

## Data

About 9,700 Phnom Penh asking-price listings (Condo, Villa, Flat, House, Shophouse, Twin Villa, Link House)
scraped from khmer24.com, realestate.com.kh and cambodiaproperty.asia, then cleaned, de-duplicated and
imputed. The full pipeline, column meanings and caveats are in [`docs/data/dataset.md`](docs/data/dataset.md).

Caveats worth knowing:
- Prices are **asking prices**, not what the property sold for.
- Missing values (area, bedrooms, bathrooms, ...) are imputed, with `*_missing` flags kept as features.
- Only a small part of the data (listings from realestate.com.kh) has photos.

## Models and results

Every model is scored with the same 5-fold cross-validation, stratified by property type
(`laboratory/engines/common.py`). Results are in `laboratory/models/<model>/summary.json`.

| Model | R² | Median error | MAE |
|---|---|---|---|
| Median price-per-m² baseline | 0.695 | 26.9% | $133k |
| Linear regression | 0.717 | 26.1% | $127k |
| Ridge regression | 0.715 | 26.3% | $128k |
| Neural network (embeddings + MLP, PyTorch) | 0.835 | 18.9% | $92k |
| **Gradient boosting** (`HistGradientBoostingRegressor`) | **0.904** | **10.0%** | **$58k** |

Gradient boosting is the best model, as is typical for a table of this size
(see [`docs/findings/gradient_boosting.md`](docs/findings/gradient_boosting.md)). The web app currently
serves the neural network. Switching it to gradient boosting is planned.

### Photo classifier

The photo feature uses a pre-trained [CLIP](https://huggingface.co/openai/clip-vit-base-patch32) model to turn a
photo into a vector (CLIP itself is not trained here). A logistic regression trained on those vectors predicts
the property type, and nearest vectors give the "looks like your photo" listings.

Cross-validated by listing (a listing's photos never split between train and test), on 315 listings and
1,306 photos:

| Method | Accuracy |
|---|---|
| Always guess the most common type | 31% |
| CLIP text prompts only (zero-shot) | 29% |
| Our classifier, one photo | 49% |
| Our classifier, averaging a listing's photos | 64% |

This is a suggestion, not a verdict: Villa and Twin Villa are often confused, Flat has few examples and Condo
has no photos. Expect lower accuracy on phone photos than on the agent photos it learned from.
Details in `laboratory/models/image_classifier/metrics.json`.

## Running it

Python 3.11 and Node are needed.

**Backend** (from `server/`):

```bash
pip install -r requirements.txt
python -m uvicorn app.main:app --port 8000      # docs at http://localhost:8000/docs
python -m pytest                                # tests
```

The first photo upload downloads the CLIP model (about 600 MB, once) and takes a few seconds.

**Frontend** (from `web/`):

```bash
npm install
npm run dev                                     # http://localhost:5173
```

The frontend talks to `http://localhost:8000` by default; set `VITE_API_URL` to change it.

## Reproducing the machine learning

Run from `laboratory/`:

```bash
pip install -r requirements.txt

# neural network, 5-fold CV (settings in configs/neural_network_config.yml)
python -m engines.neural_network.train

# photo classifier
python scripts/build_image_embeddings.py        # downloads listing photos, computes CLIP vectors
python -m engines.image_classifier.train        # trains and scores the type classifier
```

The baselines and gradient boosting are notebooks in `laboratory/engines/<model>/`. Compare all models in
`laboratory/evaluate/compare_models.ipynb`.

The downloaded photos (`laboratory/data/images/`) are a local cache and are not in git. The computed vectors
and the trained classifier are committed, so the app runs without them.

## Documentation

- [`docs/methodology.md`](docs/methodology.md): the original plan
- [`docs/data/dataset.md`](docs/data/dataset.md): sources, cleaning pipeline, columns
- [`docs/findings/gradient_boosting.md`](docs/findings/gradient_boosting.md): why trees win on this data
- [`docs/notes/`](docs/notes/README.md): work log, one note per commit

## Limitations and next steps

- Predicts asking prices, which usually sit above sale prices.
- Location is only district, commune and project name, with no coordinates or distance features.
- The photo classifier needs more labeled photos before it can be relied on.
- Planned: serve gradient boosting in the app, add XGBoost, LightGBM, CatBoost and Random Forest to the
  benchmark, hyperparameter tuning, SHAP explanations, and checks for duplicate listings across CV folds.
