"""Download the listing photos and turn each into a CLIP embedding.

Usage (from laboratory/):  python scripts/build_image_embeddings.py

Reads data/clean/data_with_image.csv (listings with photos, never used for the price model) and writes
  data/images/<listing row>_<n>.jpg          the downloaded photos (cache, git-ignored)
  data/clean/image_embeddings.npz            embeddings + listing row + property type, one row per photo

Static map images are skipped: they say nothing about the building.
"""
import io
import os
from pathlib import Path

os.environ.setdefault("USE_TF", "0")  # transformers should not load a broken TensorFlow

import numpy as np
import pandas as pd
import requests
import torch
from PIL import Image
from tqdm import tqdm
from transformers import CLIPModel, CLIPProcessor

LAB = Path(__file__).resolve().parents[1]
GALLERY = LAB / "data" / "clean" / "data_with_image.csv"
CACHE = LAB / "data" / "images"
OUT = LAB / "data" / "clean" / "image_embeddings.npz"
CLIP = "openai/clip-vit-base-patch32"


def photo_urls(cell: str) -> list[str]:
    return [u.strip() for u in cell.split("|") if u.strip().startswith("http") and "static-maps" not in u]


def download(url: str, path: Path) -> Image.Image | None:
    if path.exists():
        return Image.open(path).convert("RGB")
    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()
        image = Image.open(io.BytesIO(response.content)).convert("RGB")
    except Exception as error:  # a dead link only costs one photo
        print(f"skip {url}: {error}")
        return None
    image.save(path, quality=90)
    return image


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    gallery = pd.read_csv(GALLERY, encoding="utf-8-sig", keep_default_na=False)
    model, processor = CLIPModel.from_pretrained(CLIP).eval(), CLIPProcessor.from_pretrained(CLIP)

    rows, types, files, vectors = [], [], [], []
    for row, listing in tqdm(gallery.iterrows(), total=len(gallery), desc="listings"):
        for n, url in enumerate(photo_urls(listing["image_urls"])):
            path = CACHE / f"{row}_{n}.jpg"
            image = download(url, path)
            if image is None:
                continue
            with torch.no_grad():
                vector = model.get_image_features(**processor(images=image, return_tensors="pt"))
            vector = vector / vector.norm(dim=-1, keepdim=True)
            vectors.append(vector[0].numpy())
            rows.append(row)
            types.append(listing["property_type"])
            files.append(path.name)

    np.savez_compressed(OUT, embeddings=np.array(vectors, dtype=np.float32), row=np.array(rows),
                        property_type=np.array(types), filename=np.array(files))
    print(f"{len(vectors)} photos from {len(set(rows))} listings -> {OUT}")


if __name__ == "__main__":
    main()
