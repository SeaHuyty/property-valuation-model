"""Run from server/:  python -m pytest"""
import pytest
from fastapi.testclient import TestClient

from app.main import app

CONDO = {"property_type": "Condo", "district": "Chamkar Mon", "area_m2": 60, "bedrooms": 1, "bathrooms": 1}
VILLA = {"property_type": "Villa", "district": "Sen Sok", "area_m2": 200}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_options(client):
    body = client.get("/api/options").json()
    assert "Condo" in body["property_types"]
    assert "Chamkar Mon" in body["locations"]["Phnom Penh"]


@pytest.mark.parametrize("payload, area_type", [(CONDO, "floor"), (VILLA, "land")])
def test_predict(client, payload, area_type):
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["price_low_usd"] < body["price_usd"] < body["price_high_usd"]
    assert body["area_type"] == area_type
    assert 0 < len(body["comparables"]) <= 40
    assert all(c["property_type"] == payload["property_type"] for c in body["comparables"])


def test_factors_add_up_to_the_estimate(client):
    body = client.post("/api/predict", json=VILLA).json()
    total = body["baseline_usd"] + sum(f["effect_usd"] for f in body["factors"])
    assert abs(total - body["price_usd"]) < 10  # rounding only
    assert {f["name"] for f in body["factors"]} >= {"Location", "Size"}


def test_district_stats(client):
    stats = client.get("/api/options").json()["district_stats"]
    condo = next(s for s in stats if s["property_type"] == "Condo" and s["district"] == "Chamkar Mon")
    assert condo["listings"] > 0 and condo["median_price_per_m2"] > 0


def test_bigger_property_costs_more(client):
    price = lambda area: client.post("/api/predict", json=VILLA | {"area_m2": area}).json()["price_usd"]
    assert price(500) > price(150)


@pytest.mark.parametrize("change", [
    {"district": "Atlantis"},
    {"province": "Atlantis"},
    {"property_type": "Land"},
    {"area_m2": 5},
    {"area_m2": -1},
    {"bedroom": 2},  # misspelled field
])
def test_bad_input_is_rejected(client, change):
    assert client.post("/api/predict", json=CONDO | change).status_code == 422


def test_warns_outside_phnom_penh(client):
    payload = CONDO | {"province": "Siem Reap", "district": "Siem Reap"}
    assert client.post("/api/predict", json=payload).json()["warnings"]


def test_comparables(client):
    response = client.get("/api/comparables",
                          params={"property_type": "Flat", "district": "Mean Chey", "area_m2": 80, "limit": 3})
    assert response.status_code == 200
    assert len(response.json()) == 3


def test_comparables_with_photos_only(client, monkeypatch):
    import pandas as pd

    from app.services import service

    gallery = pd.DataFrame([
        {"property_type": "Flat", "province": "Phnom Penh", "district": "Mean Chey", "commune": "Unknown",
         "borey_name": "No Borey", "area_m2": 80.0, "area_m2_missing": 0, "bedrooms": 0, "bedrooms_missing": 1,
         "bathrooms": 2, "bathrooms_missing": 0, "price_usd": 100000.0, "url": "https://example.test/a",
         "image_url": "https://example.test/a.jpg", "image_urls": "https://example.test/a.jpg | https://example.test/b.jpg"},
    ])
    monkeypatch.setattr(service, "comparable_listings", lambda: gallery)
    body = client.get("/api/comparables", params={"property_type": "Flat", "district": "Mean Chey", "area_m2": 80,
                                                   "bedrooms": 3}).json()
    assert all(c["district"] == "Mean Chey" for c in body)  # only the chosen district
    assert body[0]["image_url"] == "https://example.test/a.jpg"  # listings with a photo come first
    assert all(c["image_url"] is None for c in body[1:])  # the rest have no photo
    assert body[0]["bedrooms"] is None and body[0]["bathrooms"] == 2
    assert body[0]["image_url"] == "https://example.test/a.jpg" and len(body[0]["image_urls"]) == 2
