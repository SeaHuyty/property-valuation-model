"""Run from server/:  uvicorn app.main:app --reload   (interactive docs at /docs)"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.api import router
from app.models import model
from app.services import service


@asynccontextmanager
async def lifespan(_: FastAPI):
    for segment in model.MODEL_DIRS:  # load at startup, so a missing model or dataset fails right away
        model.predictor(segment)
    service.options()
    yield


app = FastAPI(title="Property Valuation API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # the Vite dev server
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
app.include_router(router)
