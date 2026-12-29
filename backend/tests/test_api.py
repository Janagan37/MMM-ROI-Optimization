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


def compare(spend=None, **extra):
    r = client.post("/api/compare-plan", json={"spend": spend or {}, **extra})
    assert r.status_code == 200, r.text
    return r.json()


def recommended_spend():
    plan = client.post("/api/optimize", json={}).json()
    return {c["channel_id"]: c["recommended_weekly_lakh"] for c in plan["channels"]}


def test_own_plan_starts_from_today_and_shows_what_the_recommendation_would_add():
    r = compare()
    assert r["yours"]["net"] == pytest.approx(r["current"]["net"])
    assert r["verdict"] == "worse"
    assert r["net_difference"] == pytest.approx(r["yours"]["net"] - r["recommended"]["net"])
    assert r["net_difference_low"] <= r["net_difference"] <= r["net_difference_high"] < 0
    assert r["biggest_gap"] and not r["outside_history"] and r["best_for_your_budget"] is None


def test_own_plan_equal_to_the_recommendation_is_too_close_to_call():
    assert compare(recommended_spend())["verdict"] == "too close to call"


def test_spend_beyond_anything_seen_is_not_judged():
    r = compare({"tv": 90_000})
    assert r["verdict"] == "not enough evidence"
    assert r["outside_history"] == ["tv"]


def test_a_different_total_is_also_split_the_best_way():
    today = client.post("/api/optimize", json={}).json()["channels"]
    r = compare({c["channel_id"]: c["current_weekly_lakh"] * 0.8 for c in today})
    best = r["best_for_your_budget"]
    assert best["spend_lakh"] == pytest.approx(r["yours"]["spend_lakh"], rel=1e-6)
    assert best["net"] >= r["yours"]["net"]


@pytest.mark.parametrize("spend", [{"tv": -1}, {"billboard": 5}])
def test_impossible_plans_are_rejected(spend):
    assert client.post("/api/compare-plan", json={"spend": spend}).status_code == 422
