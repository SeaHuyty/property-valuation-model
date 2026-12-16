"""What the endpoints do: dropdown options, comparable listings and valuation."""
from functools import lru_cache

import numpy as np
import pandas as pd

from app.database import comparable_listings, listings
from app.models import image_model, model
from app.schemas.schema import Comparable, DistrictStat, ImageAnalysis, Options, Prediction, PropertyInput, TypeGuess

# The same minimums the training data was filtered with (laboratory/data/analysis/filter_data.ipynb).
MIN_AREA_M2 = {"Condo": 25, "Flat": 25, "House": 30, "Link House": 30, "Shophouse": 30,
               "Twin Villa": 50, "Villa": 50}

# order of the type tabs in the UI
TYPE_ORDER = ["House", "Link House", "Shophouse", "Villa", "Twin Villa", "Flat", "Condo"]


def _type_rank(name: str) -> tuple[int, str]:
    return (TYPE_ORDER.index(name) if name in TYPE_ORDER else len(TYPE_ORDER), name)


MAX_COMPARABLES = 40  # the page shows a few and loads more on request


class InvalidInput(ValueError):
    pass


@lru_cache
def options() -> Options:
    data = listings()
    locations: dict[str, dict[str, list[str]]] = {}
    for (province, district), group in data.groupby(["province", "district"]):
        locations.setdefault(province, {})[district] = sorted(group["commune"].unique())
    return Options(
        property_types=sorted(data["property_type"].unique(), key=_type_rank),
        title_deeds=sorted(data["title_deed"].unique()),
        boreys=sorted(data["borey_name"].unique()),
        locations=locations,
        min_area_m2=MIN_AREA_M2,
        district_stats=_district_stats(),
    )


def _district_stats() -> list[DistrictStat]:
    """Median asking price per m2, from listings that stated their area."""
    data = listings()
    data = data[data["area_m2_missing"] == 0]
    per_m2 = data["price_usd"] / data["area_m2"]
    groups = per_m2.groupby([data["property_type"], data["province"], data["district"]])
    return [
        DistrictStat(property_type=t, province=p, district=d,
                     median_price_per_m2=round(float(v.median()), 2), listings=len(v))
        for (t, p, d), v in groups
    ]


def comparables(property_type: str, district: str, area_m2: float,
                bedrooms: int | None = None, limit: int = 5) -> list[Comparable]:
    """Listings of the same type in the same district, closest in size.

    Listings with a photo come first; the rest are filled from the training listings (no photo)."""
    columns = ["property_type", "district", "commune", "borey_name", "area_m2", "area_m2_missing",
               "bedrooms", "bedrooms_missing", "bathrooms", "bathrooms_missing", "price_usd"]
    gallery = comparable_listings()
    pool = listings()[columns].assign(url="", image_url="", image_urls="", has_photo=False)
    if gallery is not None:
        photos = gallery[columns + ["url", "image_url", "image_urls"]].assign(has_photo=True)
        key = ["district", "commune", "area_m2", "price_usd"]  # the same listing, once with and once without a photo
        pool = pool[~pool.set_index(key).index.isin(photos.set_index(key).index)]
        pool = pd.concat([photos, pool], ignore_index=True)
    match = pool[(pool["property_type"] == property_type) & (pool["district"] == district)]

    distance = np.abs(np.log(match["area_m2"] / area_m2))
    distance += match["area_m2_missing"]  # an imputed area is a poor match
    if bedrooms is not None:
        distance += 0.15 * (match["bedrooms"] - bedrooms).abs().where(match["bedrooms_missing"] == 0, 1)

    ranked = match.assign(no_photo=~match["has_photo"], distance=distance)
    ranked = ranked.sort_values(["no_photo", "distance"]).head(limit)

    return [
        Comparable(
            property_type=r.property_type,
            district=r.district,
            commune=r.commune,
            borey_name=r.borey_name,
            area_m2=r.area_m2,
            bedrooms=None if r.bedrooms_missing else int(r.bedrooms),
            bathrooms=None if r.bathrooms_missing else int(r.bathrooms),
            price_usd=r.price_usd,
            price_per_m2=round(r.price_usd / r.area_m2, 2),
            **_photo(r),
        )
        for r in ranked.itertuples()
    ]


def _photo(row) -> dict:
    if not row.has_photo:
        return {}
    return {"url": row.url, "image_url": row.image_url,
            "image_urls": [u for u in row.image_urls.split(" | ") if u]}


def _check(item: PropertyInput) -> list[str]:
    """Reject impossible input; return warnings for input the model knows little about."""
    districts = options().locations.get(item.province)
    if districts is None:
        raise InvalidInput(f"Unknown province: {item.province}")
    if item.district not in districts:
        raise InvalidInput(f"Unknown district in {item.province}: {item.district}")
    minimum = MIN_AREA_M2[item.property_type]
    if item.area_m2 < minimum:
        raise InvalidInput(f"Area for a {item.property_type} must be at least {minimum} m2")

    warnings = []
    if item.province != "Phnom Penh":
        warnings.append("About 95% of the training data is from Phnom Penh, so this estimate is less reliable.")
    if item.commune != "Unknown" and item.commune not in districts[item.district]:
        warnings.append(f"No training data for commune '{item.commune}' in {item.district}.")
    if item.borey_name not in options().boreys:
        warnings.append(f"No training data for borey '{item.borey_name}'.")
    data = listings()
    areas = data.loc[data["property_type"] == item.property_type, "area_m2"]
    if item.area_m2 > areas.quantile(0.99):
        warnings.append("This area is larger than 99% of similar listings, so this estimate is less reliable.")
    return warnings


def valuate(item: PropertyInput) -> Prediction:
    warnings = _check(item)
    price = model.predict_price(item.model_dump())
    low, high = model.price_range(price)
    baseline, baseline_label, factors = model.explain(item.model_dump())
    return Prediction(
        price_usd=round(price),
        price_low_usd=round(low),
        price_high_usd=round(high),
        range_coverage=model.RANGE_COVERAGE,
        price_per_m2=round(price / item.area_m2, 2),
        area_type="floor" if item.property_type == "Condo" else "land",
        baseline_usd=round(baseline),
        baseline_label=baseline_label,
        factors=factors,
        warnings=warnings,
        comparables=comparables(item.property_type, item.district, item.area_m2, item.bedrooms, limit=MAX_COMPARABLES),
    )


def analyze_image(image_bytes: bytes, limit: int = 6) -> ImageAnalysis:
    """Guess the property type from a photo and find listings whose photos look alike."""
    vector = image_model.embed(image_bytes)
    guesses = sorted(image_model.type_probabilities(vector).items(), key=lambda kv: -kv[1])
    gallery = comparable_listings()
    similar = []
    for row, similarity in image_model.similar_rows(vector, limit * 2):
        if gallery is None or row not in gallery.index:
            continue
        r = gallery.loc[row]
        similar.append(Comparable(
            property_type=r["property_type"], district=r["district"], commune=r["commune"],
            borey_name=r["borey_name"], area_m2=r["area_m2"],
            bedrooms=None if r["bedrooms_missing"] else int(r["bedrooms"]),
            bathrooms=None if r["bathrooms_missing"] else int(r["bathrooms"]),
            price_usd=r["price_usd"], price_per_m2=round(r["price_usd"] / r["area_m2"], 2),
            url=r["url"], image_url=r["image_url"],
            image_urls=[u for u in r["image_urls"].split(" | ") if u],
            similarity=round(similarity, 3)))
    return ImageAnalysis(
        type_guesses=[TypeGuess(property_type=t, probability=round(p, 3)) for t, p in guesses[:3]],
        similar=similar[:limit])
