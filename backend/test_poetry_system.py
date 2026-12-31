"""
Comprehensive test suite for:
- Dataset loading, missing values, duplicates, category distribution
- Manual Binary Search (multiple matches, single/melody matches, unsuccessful searches)
- Sindhi keyword search & category/melody filters
- TF-IDF Recommendation system (self-exclusion, configurable limit, reasons)
- FastAPI endpoints (/api/health, /api/poetry, /api/search, /api/categories, /api/recommendations/{id}, /api/statistics)
"""

from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND_DIR))

from main import app  # noqa: E402
from poetry_engine import SindhiPoetryEngine, manual_binary_search_all  # noqa: E402


DATASET_PATH = BACKEND_DIR.parent / "Sindhi_Poetry_Dataset.csv"


@pytest.fixture(scope="module")
def engine() -> SindhiPoetryEngine:
    return SindhiPoetryEngine(DATASET_PATH)


@pytest.fixture(scope="module")
def client() -> TestClient:
    with TestClient(app) as c:
        yield c


def test_dataset_loading_and_stats(engine: SindhiPoetryEngine):
    assert engine.stats["total_rows"] == 43858
    assert engine.stats["clean_rows"] == 43857
    assert engine.stats["total_columns"] == 8
    assert engine.stats["duplicate_rows"] == 6
    assert engine.stats["category_column_in_csv"] == "peotry_type"

    cat_map = {c["name"]: c["count"] for c in engine.categories}
    assert cat_map["بيت"] == 41298
    assert cat_map["وائي"] == 2559
    assert engine.stats["is_imbalanced"] is True


def test_manual_binary_search_multiple_matches(engine: SindhiPoetryEngine):
    # Search for "وائي" in category-sorted list using manual Binary Search
    waee_records, comps = engine.binary_search_by_category("وائي")
    assert len(waee_records) == 2559
    assert all(r["poetry_type"] == "وائي" for r in waee_records)
    assert comps > 0

    bait_records, _ = engine.binary_search_by_category("بيت")
    assert len(bait_records) == 41298
    assert all(r["poetry_type"] == "بيت" for r in bait_records)

    # Search by melody using manual Binary Search
    kalyan_records, mel_comps = engine.binary_search_by_melody("سُر ڪلياڻ")
    assert len(kalyan_records) == 948
    assert all(r["melody"] == "سُر ڪلياڻ" for r in kalyan_records)
    assert mel_comps > 0


def test_manual_binary_search_unsuccessful(engine: SindhiPoetryEngine):
    missing_cat, comps1 = engine.binary_search_by_category("غيرموجود_صنف")
    assert missing_cat == []
    assert comps1 > 0

    missing_mel, comps2 = engine.binary_search_by_melody("سُر نامعلوم")
    assert missing_mel == []
    assert comps2 > 0

    # Also test direct manual_binary_search_all on empty list
    empty_res, empty_comps = manual_binary_search_all([], "بيت", lambda r: r["poetry_type"])
    assert empty_res == []
    assert empty_comps == 0


def test_keyword_search_and_filters(engine: SindhiPoetryEngine):
    res_all = engine.search_poetry(query="الله", page=1, limit=10)
    assert res_all["total"] > 0
    assert len(res_all["items"]) == 10
    assert res_all["binary_search_used"] is False

    res_waee = engine.search_poetry(query="الله", category="وائي", page=1, limit=10)
    assert res_waee["total"] > 0
    assert res_waee["total"] < res_all["total"]
    assert res_waee["binary_search_used"] is True
    assert all(item["poetry_type"] == "وائي" for item in res_waee["items"])

    res_none = engine.search_poetry(query="xyz_nonexistent_sindhi_token_123")
    assert res_none["total"] == 0
    assert res_none["items"] == []


def test_recommendations_engine(engine: SindhiPoetryEngine):
    target_id = 0
    rec_3 = engine.recommend_poetry(target_id, limit=3)
    assert rec_3 is not None
    assert rec_3["count"] == 3
    assert all(item["id"] != target_id for item in rec_3["recommendations"])
    assert all(len(item["reasons"]) > 0 for item in rec_3["recommendations"])

    rec_7 = engine.recommend_poetry(target_id, limit=7)
    assert rec_7 is not None
    assert rec_7["count"] == 7
    assert all(item["id"] != target_id for item in rec_7["recommendations"])

    assert engine.recommend_poetry(9999999) is None


def test_api_endpoints(client: TestClient):
    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"
    assert r_health.json()["records_count"] == 43857

    r_stats = client.get("/api/statistics")
    assert r_stats.status_code == 200
    stats = r_stats.json()
    assert stats["total_rows"] == 43858
    assert stats["smote_summary"]["after_smote"]["وائي"] == 33038

    r_cats = client.get("/api/categories")
    assert r_cats.status_code == 200
    assert r_cats.json()["total_categories"] == 2

    r_poetry = client.get("/api/poetry?page=1&limit=5")
    assert r_poetry.status_code == 200
    assert len(r_poetry.json()["items"]) == 5

    r_featured = client.get("/api/poetry?featured=true")
    assert r_featured.status_code == 200
    assert len(r_featured.json()["items"]) == 6

    r_detail = client.get("/api/poetry/0")
    assert r_detail.status_code == 200
    assert r_detail.json()["id"] == 0

    r_detail_404 = client.get("/api/poetry/9999999")
    assert r_detail_404.status_code == 404

    r_search = client.get("/api/search", params={"q": "الله", "category": "بيت", "page": 1, "limit": 5})
    assert r_search.status_code == 200
    search_data = r_search.json()
    assert search_data["binary_search_used"] is True
    assert search_data["total"] > 0

    r_recs = client.get("/api/recommendations/0?limit=4")
    assert r_recs.status_code == 200
    recs_data = r_recs.json()
    assert recs_data["count"] == 4
    assert all(item["id"] != 0 for item in recs_data["recommendations"])

    r_recs_404 = client.get("/api/recommendations/9999999")
    assert r_recs_404.status_code == 404
