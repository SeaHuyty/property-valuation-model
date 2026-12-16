
"""HTTP endpoints. Logic lives in services/."""
from fastapi import APIRouter, File, HTTPException, Query, UploadFile


from app.schemas.schema import Comparable, ImageAnalysis, Options, Prediction, PropertyInput, PropertyType
from app.models import image_model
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


MAX_IMAGE_BYTES = 8 * 1024 * 1024


@router.post("/analyze-image", response_model=ImageAnalysis)
async def analyze_image(file: UploadFile = File(...)) -> ImageAnalysis:
    """A photo in; the likely property types and listings with similar-looking photos out."""
    if not image_model.available():
        raise HTTPException(status_code=503, detail="The photo model is not trained yet.")
    data = await file.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="The photo is larger than 8 MB.")
    try:
        return service.analyze_image(data)
    except image_model.BadImage as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
