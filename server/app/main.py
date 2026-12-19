import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.api import router
from app.models import model
from app.services import service


@asynccontextmanager
async def lifespan(_: FastAPI):
    for segment in model.SEGMENTS:
        model.predictor(segment)
    service.options()
    yield


# Extra frontend addresses for deployment, comma-separated (e.g. https://my-app.vercel.app)
EXTRA_ORIGINS = [o.strip().rstrip("/") for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]

app = FastAPI(title="Property Valuation API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", *EXTRA_ORIGINS],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
app.include_router(router)
