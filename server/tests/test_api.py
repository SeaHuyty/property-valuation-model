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
    assert len(body["comparables"]) == 5
    assert all(c["property_type"] == payload["property_type"] for c in body["comparables"])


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
