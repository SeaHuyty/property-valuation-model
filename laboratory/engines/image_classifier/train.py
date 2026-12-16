"""Train and score the property-type photo classifier.

Usage (from laboratory/):  python -m engines.image_classifier.train
(run scripts/build_image_embeddings.py first)

A photo is turned into a CLIP embedding (scripts/build_image_embeddings.py), then a logistic regression
predicts the property type from it. Scores come from 5-fold cross-validation GROUPED BY LISTING: the five
photos of one listing are near-duplicates, so they must never be split between train and test.

Two reference points are scored the same way:
  majority  always predict the most common type
  zero-shot CLIP guesses the type from text prompts alone, with no training on our listings
Writes models/image_classifier/{metrics.json, model.joblib}.
"""
import json
import os
from pathlib import Path

os.environ.setdefault("USE_TF", "0")

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedGroupKFold

LAB = Path(__file__).resolve().parents[2]
EMBEDDINGS = LAB / "data" / "clean" / "image_embeddings.npz"
OUT = LAB / "models" / "image_classifier"
CLIP = "openai/clip-vit-base-patch32"

PROMPTS = {
    "Villa": "a photo of a large detached luxury villa",
    "Twin Villa": "a photo of a twin villa, two semi-detached houses sharing one wall",
    "House": "a photo of a single detached house",
    "Link House": "a photo of a narrow row house in a terrace of connected houses",
    "Shophouse": "a photo of a shophouse, a narrow building with a shop on the ground floor",
    "Flat": "a photo of a flat, a small apartment building",
    "Condo": "a photo of a modern condominium high-rise tower",
}


def zero_shot(embeddings: np.ndarray, classes: list[str]) -> np.ndarray:
    from transformers import CLIPModel, CLIPTokenizer

    model, tokenizer = CLIPModel.from_pretrained(CLIP).eval(), CLIPTokenizer.from_pretrained(CLIP)
    import torch

    with torch.no_grad():
        text = model.get_text_features(**tokenizer([PROMPTS[c] for c in classes], padding=True, return_tensors="pt"))
    text = (text / text.norm(dim=-1, keepdim=True)).numpy()
    return (embeddings @ text.T).argmax(axis=1)


def main() -> None:
    data = np.load(EMBEDDINGS)
    x, y, groups = data["embeddings"], data["property_type"], data["row"]
    classes = sorted(set(y))
    y_idx = np.array([classes.index(t) for t in y])

    # types with too few listings to score are left out of training and scoring
    counts = {c: len(set(groups[y == c])) for c in classes}
    print("listings per type:", counts)

    folds = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    pred = np.zeros(len(y), dtype=int)
    proba = np.zeros((len(y), len(classes)))
    for train, test in folds.split(x, y_idx, groups):
        clf = LogisticRegression(max_iter=2000, C=10, class_weight="balanced").fit(x[train], y_idx[train])
        proba[np.ix_(test, clf.classes_)] = clf.predict_proba(x[test])
        pred[test] = proba[test].argmax(axis=1)

    def score(p: np.ndarray) -> dict:
        return {"accuracy": round(accuracy_score(y_idx, p), 4),
                "macro_f1": round(f1_score(y_idx, p, average="macro"), 4)}

    # one vote per listing: average the photos' probabilities (what a user with several photos would get)
    listing_pred = {g: proba[groups == g].mean(axis=0).argmax() for g in set(groups)}
    listing_true = {g: y_idx[groups == g][0] for g in set(groups)}
    listing_acc = np.mean([listing_pred[g] == listing_true[g] for g in listing_true])

    metrics = {
        "classes": classes,
        "photos": int(len(y)), "listings": int(len(set(groups))),
        "per_photo": score(pred),
        "per_listing_accuracy": round(float(listing_acc), 4),
        "majority_baseline": score(np.full(len(y), np.bincount(y_idx).argmax())),
        "zero_shot_clip": score(zero_shot(x, classes)),
        "confusion_matrix": confusion_matrix(y_idx, pred).tolist(),
    }
    print(json.dumps(metrics, indent=2))

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
    final = LogisticRegression(max_iter=2000, C=10, class_weight="balanced").fit(x, y_idx)
    joblib.dump({"model": final, "classes": classes, "clip": CLIP}, OUT / "model.joblib")
    print("saved", OUT / "model.joblib")


if __name__ == "__main__":
    main()
