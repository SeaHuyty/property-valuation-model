"""HTTP endpoints. Logic lives in services/."""
from fastapi import APIRouter, HTTPException, Query

from app.schemas.schema import Comparable, Options, Prediction, PropertyInput, PropertyType
from app.services import service

router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/options", response_model=Options)
def get_options() -> Options:
    return service.options()


@router.post("/predict", response_model=Prediction)
def predict(item: PropertyInput) -> Prediction:
    try:
        return service.valuate(item)
    except service.InvalidInput as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/comparables", response_model=list[Comparable])
def get_comparables(
    property_type: PropertyType,
    district: str,
    area_m2: float = Query(gt=0),
    bedrooms: int | None = Query(None, ge=0),
    limit: int = Query(5, ge=1, le=20),
) -> list[Comparable]:
    return service.comparables(property_type, district, area_m2, bedrooms, limit)
