"""The photo model: CLIP turns a photo into a vector; a classifier reads the property type from it,
and nearest vectors give listings that look alike. Trained by laboratory/engines/image_classifier/train.py."""
import io
import os
from functools import lru_cache

os.environ.setdefault("USE_TF", "0")  # transformers should not load TensorFlow

import joblib
import numpy as np
import torch
from PIL import Image

from app.database import LAB

CLASSIFIER_PATH = LAB / "models" / "image_classifier" / "model.joblib"
EMBEDDINGS_PATH = LAB / "data" / "clean" / "image_embeddings.npz"


class BadImage(ValueError):
    pass


@lru_cache
def _clip():
    from transformers import CLIPModel, CLIPProcessor

    name = _classifier()["clip"]
    return CLIPModel.from_pretrained(name).eval(), CLIPProcessor.from_pretrained(name)


@lru_cache
def _classifier() -> dict:
    return joblib.load(CLASSIFIER_PATH)


@lru_cache
def _gallery() -> dict:
    data = np.load(EMBEDDINGS_PATH)
    return {"embeddings": data["embeddings"], "row": data["row"]}


def available() -> bool:
    return CLASSIFIER_PATH.exists() and EMBEDDINGS_PATH.exists()


def embed(image_bytes: bytes) -> np.ndarray:
    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception as error:
        raise BadImage("That file is not an image we can read (use JPG, PNG or WebP).") from error
    model, processor = _clip()
    with torch.no_grad():
        vector = model.get_image_features(**processor(images=image, return_tensors="pt"))
    return (vector / vector.norm(dim=-1, keepdim=True))[0].numpy()


def type_probabilities(vector: np.ndarray) -> dict[str, float]:
    classifier = _classifier()
    return dict(zip(classifier["classes"], classifier["model"].predict_proba([vector])[0].tolist()))


def similar_rows(vector: np.ndarray, limit: int) -> list[tuple[int, float]]:
    """(gallery row, cosine similarity) of the closest listings, each listing once by its best photo."""
    gallery = _gallery()
    scores = gallery["embeddings"] @ vector
    best: dict[int, float] = {}
    for row, score in zip(gallery["row"], scores):
        best[int(row)] = max(best.get(int(row), -1.0), float(score))
    return sorted(best.items(), key=lambda item: -item[1])[:limit]
