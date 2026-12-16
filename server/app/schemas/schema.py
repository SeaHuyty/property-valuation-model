"""Request and response shapes of the API. This is the contract the frontend relies on."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

PropertyType = Literal["Condo", "Flat", "House", "Link House", "Shophouse", "Twin Villa", "Villa"]
TitleDeed = Literal["Hard Title", "Strata Title", "Soft Title", "Long-Term Leasehold", "Unknown"]


class PropertyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")  # a misspelled field is an error, not silently ignored

    property_type: PropertyType
    province: str = "Phnom Penh"
    district: str
    commune: str = "Unknown"
    borey_name: str = "No Borey"
    title_deed: TitleDeed = "Unknown"

    area_m2: float = Field(gt=0, le=20_000, description="Condo: unit floor area. Other types: land area.")
    # Leave these out when unknown: a typical value for the property type is used.
    land_width_m: float | None = Field(None, gt=0, le=200, description="Ignored for condos")
    land_length_m: float | None = Field(None, gt=0, le=300, description="Ignored for condos")
    floor_level: int | None = Field(None, ge=0, le=70, description="Condos only")
    bedrooms: int | None = Field(None, ge=0, le=12)
    bathrooms: int | None = Field(None, ge=0, le=14)

    has_gym: bool = False
    has_lift: bool = False
    has_parking: bool = False
    has_pool: bool = False
    has_sauna: bool = False
    on_main_road: bool = False


class Comparable(BaseModel):
    property_type: str
    district: str
    commune: str
    borey_name: str
    area_m2: float
    bedrooms: int | None  # None = the listing did not say
    bathrooms: int | None
    price_usd: float
    price_per_m2: float
    # Where the listing came from. Empty until the photo file has been built.
    url: str | None = None
    image_url: str | None = None
    image_urls: list[str] = []
    similarity: float | None = Field(None, description="Photo search only: 0-1, how alike the photos look")


class TypeGuess(BaseModel):
    property_type: PropertyType
    probability: float


class ImageAnalysis(BaseModel):
    type_guesses: list[TypeGuess] = Field(description="Most likely first. Types the photo set can't tell apart are low.")
    similar: list[Comparable] = Field(description="Listings whose photos look most like the upload")


class Factor(BaseModel):
    name: str
    value: str = Field(description="What the user entered for this factor")
    effect_usd: float = Field(description="How much it moves the price compared with a typical listing")


class Prediction(BaseModel):
    price_usd: float
    price_low_usd: float
    price_high_usd: float
    range_coverage: float = Field(description="Share of test listings whose price fell inside such a range")
    price_per_m2: float
    area_type: Literal["floor", "land"]
    baseline_usd: float = Field(description="Price of a typical listing of the same type")
    baseline_label: str
    factors: list[Factor] = Field(description="Biggest effect first; they add up to price_usd - baseline_usd")
    warnings: list[str]
    comparables: list[Comparable]


class DistrictStat(BaseModel):
    property_type: str
    province: str
    district: str
    median_price_per_m2: float
    listings: int


class Options(BaseModel):
    property_types: list[str]
    title_deeds: list[str]
    boreys: list[str]
    locations: dict[str, dict[str, list[str]]] = Field(description="province -> district -> communes")
    min_area_m2: dict[str, float]
    district_stats: list[DistrictStat] = Field(description="Typical asking price per type and district")
