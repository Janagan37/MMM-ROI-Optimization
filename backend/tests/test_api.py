"""Runs against the local database; needs `python -m app.pipeline all` first."""
import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


@pytest.mark.parametrize("path", ["meta", "overview", "sales", "products", "channels", "roi",
                                  "competitors", "external", "trends", "model", "recommendations"])
def test_endpoint_returns_data(path):
    r = client.get(f"/api/{path}")
    assert r.status_code == 200, r.text
    assert r.json()


def test_filters_narrow_the_result():
    all_ = client.get("/api/overview").json()["kpis"]
    one = client.get("/api/overview", params={"region": "S", "channel": "tv",
                                              "start": "2025-01-01", "end": "2025-12-31"}).json()["kpis"]
    assert 0 < one["media_spend"] < all_["media_spend"]
    assert 0 < one["incremental_policies"] < all_["incremental_policies"]


def test_filter_values_are_bound_not_interpolated():
    r = client.get("/api/sales", params={"region": "x'; DROP TABLE mi.fact_sales_weekly; --"})
    assert r.status_code == 200
    assert client.get("/api/overview").json()["kpis"]["policies"] > 0


@pytest.mark.parametrize("path", ["overview", "products", "channels", "roi", "external", "trends", "sales"])
def test_empty_selection_does_not_crash(path):
    r = client.get(f"/api/{path}", params={"start": "2030-01-01"})
    assert r.status_code == 200, r.text


def test_optimizer_keeps_the_budget_and_does_not_lose_value():
    r = client.post("/api/optimize", json={"budget_pct": 100, "flex_pct": 30}).json()
    assert r["recommended"]["spend_lakh"] == pytest.approx(r["current"]["spend_lakh"], rel=1e-6)
    assert r["recommended"]["contribution"] >= r["current"]["contribution"] - 1
    assert client.post("/api/optimize", json={"budget_pct": 500}).status_code == 422
