"""
FastAPI Backend for Sindhi Poetry Search and Recommendation System.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from poetry_engine import SindhiPoetryEngine


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = PROJECT_ROOT / "Sindhi_Poetry_Dataset.csv"

engine: SindhiPoetryEngine | None = None


def get_engine() -> SindhiPoetryEngine:
    global engine
    if engine is None:
        engine = SindhiPoetryEngine(DATASET_PATH)
    return engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    get_engine()
    yield


app = FastAPI(
    title="Sindhi Poetry Search & Recommendation API",
    description="Shah Jo Risalo search, manual Binary Search filtering, and TF-IDF recommendation API.",
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS for React Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    eng = get_engine()
    return {
        "status": "ok",
        "dataset_loaded": True,
        "records_count": len(eng.records),
        "dataset_file": DATASET_PATH.name,
    }


@app.get("/api/poetry")
def list_poetry(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    category: str | None = Query(None, description="Filter by poetry category (e.g. بيت or وائي)"),
    melody: str | None = Query(None, description="Filter by melody / Sur"),
    featured: bool = Query(False, description="Return curated featured verses"),
) -> dict[str, Any]:
    eng = get_engine()
    return eng.get_poetry_list(
        page=page,
        limit=limit,
        category=category,
        melody=melody,
        featured=featured,
    )


@app.get("/api/poetry/{poetry_id}")
def get_poetry_detail(poetry_id: int) -> dict[str, Any]:
    eng = get_engine()
    record = eng.get_by_id(poetry_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Poetry record with id {poetry_id} not found.")
    return record


@app.get("/api/search")
def search_poetry(
    q: str = Query("", description="Sindhi keyword(s) to search"),
    category: str | None = Query(None, description="Filter by poetry category using Binary Search"),
    melody: str | None = Query(None, description="Filter by melody / Sur using Binary Search"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Results per page"),
) -> dict[str, Any]:
    eng = get_engine()
    return eng.search_poetry(
        query=q,
        category=category,
        melody=melody,
        page=page,
        limit=limit,
    )


@app.get("/api/categories")
def get_categories() -> dict[str, Any]:
    eng = get_engine()
    return {
        "categories": eng.categories,
        "melodies": eng.melodies,
        "total_categories": len(eng.categories),
        "total_melodies": len(eng.melodies),
    }


@app.get("/api/recommendations/{poetry_id}")
def get_recommendations(
    poetry_id: int,
    limit: int = Query(6, ge=1, le=20, description="Number of recommendations"),
) -> dict[str, Any]:
    eng = get_engine()
    result = eng.recommend_poetry(poetry_id=poetry_id, limit=limit)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Poetry record with id {poetry_id} not found.")
    return result


@app.get("/api/statistics")
def get_statistics() -> dict[str, Any]:
    eng = get_engine()
    return eng.stats
