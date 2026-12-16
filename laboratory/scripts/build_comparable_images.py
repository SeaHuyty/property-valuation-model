"""Build data/clean/data_with_image.csv: the listings the website may show as "similar listings".

Usage (from laboratory/):  python scripts/build_comparable_images.py

Only listings with a photo are kept. Only realestate.com.kh has photos (Khmer24 photos are not
scraped), so run `scrape_realestate_kh.py --backfill-images` on the raw files first.

This file is separate from data_filtered.csv on purpose: it is never used for training, so the
model, its folds and its scores do not change. The cleaning mirrors clean_dataset.py and
analysis/filter_data.ipynb (same type groups, district spellings, price and size limits).
"""
import csv
import importlib.util
import re
from pathlib import Path

import numpy as np
import pandas as pd

LAB = Path(__file__).resolve().parents[1]
RAW = [LAB / "data" / "rawr" / "realestate_kh.csv", LAB / "data" / "rawr" / "realestate_kh_apartment.csv"]
OUT = LAB / "data" / "clean" / "data_with_image.csv"

spec = importlib.util.spec_from_file_location("clean_dataset", Path(__file__).with_name("clean_dataset.py"))
clean = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clean)  # reuse TYPE_GROUP, DISTRICT_FIX, norm_commune

# realestate.com.kh type names as scraped; "Retreat" is really a Flat and "Unit" a Link House
# (see docs/data/dataset.md, extract_title_features.py)
RAW_TYPE = {"Retreat": "Flat", "Unit": "Link House", "CommercialShophouse": "Commercial Shophouse",
            "ServicedApartment": "Serviced Apartment", "borey": "Borey", "condo": "Condo"}
MIN_PRICE = 15_000
MIN_AREA = {"Condo": 25, "Flat": 25, "Villa": 50, "Twin Villa": 50, "House": 30, "Link House": 30, "Shophouse": 30}
BED_MAX, BATH_MAX = 12, 14


def read_raw(path: Path) -> pd.DataFrame:
    with path.open(newline="", encoding="utf-8") as f:
        # a malformed row can carry extra fields under the key None: ignore them
        return pd.DataFrame([{k: v for k, v in r.items() if k} for r in csv.DictReader(f)])


def number(col: pd.Series) -> pd.Series:
    return pd.to_numeric(col.astype(str).str.replace(r"[^\d.]", "", regex=True), errors="coerce")


def main() -> None:
    d = pd.concat([read_raw(p) for p in RAW if p.exists()], ignore_index=True)
    n = {"raw rows": len(d)}

    def keep(mask, why):
        nonlocal d
        d = d[mask.fillna(False)].copy()
        n[why] = len(d)

    keep(d["image_url"].fillna("").str.startswith("http"), "has a photo")
    notes = d["notes"].fillna("")
    keep(~notes.str.contains("project|status="), "single unit, still listed")
    keep(d["province"].eq("Phnom Penh"), "Phnom Penh")

    d["property_type"] = d["property_type"].replace(RAW_TYPE).map(clean.TYPE_GROUP)
    keep(d["property_type"].notna() & d["property_type"].ne("Land"), "house / condo types")

    d["price_usd"] = number(d["price_usd"])
    keep(d["price_usd"].between(MIN_PRICE, 20_000_000), f"price >= ${MIN_PRICE:,}")

    unit = d["property_type"].eq("Condo")
    # same meaning as area_m2 in the training data: condo = unit floor area, others = land area
    land = number(d["land_area_m2"]).fillna(number(d["land_width_m"]) * number(d["land_length_m"]))
    d["area_m2"] = number(d["floor_area_m2"]).where(unit, land).round(2)
    keep(d["area_m2"] >= d["property_type"].map(MIN_AREA), "area given and not too small")
    unit = d["property_type"].eq("Condo")
    ppm = d["price_usd"] / d["area_m2"]
    keep((unit & ppm.between(200, 15_000)) | (~unit & ppm.between(5, 60_000)), "price per m2 plausible")

    for col, top in (("bedrooms", BED_MAX), ("bathrooms", BATH_MAX)):
        v = number(d[col])
        d[col] = v.where(v.between(0, top))
    keep(~(d["bathrooms"] > d["bedrooms"] + 2), "bathrooms plausible")

    d["district"] = d["district"].replace(clean.DISTRICT_FIX)
    d["commune"] = d["commune"].map(clean.norm_commune).fillna("Unknown")
    d["borey_name"] = d["borey_name"].fillna("").str.strip().str.replace(r"\s+", " ", regex=True).replace("", "No Borey")
    for col in ("bedrooms", "bathrooms"):
        d[f"{col}_missing"] = d[col].isna().astype(int)
        d[col] = d[col].fillna(0).astype(int)
    d["area_m2_missing"] = 0  # rows without an area were dropped above

    d = d.drop_duplicates("url").drop_duplicates(
        ["price_usd", "property_type", "district", "commune", "bedrooms", "bathrooms", "area_m2", "borey_name"])
    n["duplicates removed"] = len(d)

    cols = ["property_type", "province", "district", "commune", "borey_name", "area_m2", "area_m2_missing",
            "bedrooms", "bedrooms_missing", "bathrooms", "bathrooms_missing", "price_usd",
            "url", "image_url", "image_urls"]
    d[cols].to_csv(OUT, index=False, encoding="utf-8-sig")
    for step, rows in n.items():
        print(f"{rows:>6}  {step}")
    print(f"wrote {OUT.relative_to(LAB)}")
    print(d["property_type"].value_counts().to_string())


if __name__ == "__main__":
    main()
