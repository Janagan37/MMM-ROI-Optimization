"""One definition per metric, and no invented values when data is missing."""
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.analytics import insights, metrics, scoring
from app.main import app

client = TestClient(app)


def test_romi_and_cost_per_policy_are_none_when_they_cannot_be_calculated():
    assert metrics.romi(150, 100) == 0.5
    assert metrics.romi(0, 0) is None
    assert metrics.cac(1000, 4) == 250
    assert metrics.cac(1000, 0) is None


def test_every_definition_says_what_it_is_and_what_kind_of_evidence():
    for key, d in metrics.DEFINITIONS.items():
        assert d["label"] and d["meaning"] and d["evidence"] in ("recorded", "model estimate", "assumption"), key


def test_previous_window_is_the_same_length_just_before():
    weeks = pd.date_range("2024-01-01", periods=156, freq="W-MON")
    now, before, basis = insights.windows(weeks, weeks[104], weeks[155])
    assert (now[0], now[1], before[0], before[1]) == (weeks[104], weeks[155], weeks[52], weeks[103])
    assert basis == "selection"


def test_all_the_data_is_compared_as_the_last_year_against_the_year_before():
    weeks = pd.date_range("2024-01-01", periods=156, freq="W-MON")
    now, before, basis = insights.windows(weeks, None, None)
    assert (now[0], before[0]) == (weeks[104], weeks[52])
    assert basis == "last 52 weeks"


def test_no_comparison_without_an_earlier_period():
    weeks = pd.date_range("2024-01-01", periods=156, freq="W-MON")
    assert insights.windows(weeks, weeks[0], weeks[51]) is None
    assert insights.windows(weeks, pd.Timestamp("2030-01-01"), None) is None


def test_overview_compares_and_explains():
    body = client.get("/api/overview").json()
    k = body["kpis"]
    assert k["romi"] == pytest.approx(metrics.romi(k["incremental_contribution"], k["media_spend"]))
    c = body["comparison"]
    assert c["basis"] == "last 52 weeks"
    assert c["change"]["policies"] == pytest.approx(c["current"]["policies"] / c["previous"]["policies"] - 1)
    assert body["insights"] and all(i["text"] and i["evidence"] for i in body["insights"])


def test_empty_selection_has_no_numbers_rather_than_zeros():
    body = client.get("/api/overview", params={"start": "2030-01-01"}).json()
    assert all(v is None for v in body["kpis"].values())
    assert body["comparison"] is None and body["insights"] == []


def test_overview_and_roi_agree_on_every_total():
    k = client.get("/api/overview").json()["kpis"]
    rows = client.get("/api/roi").json()["channels"]
    assert sum(r["spend_lakh"] for r in rows) * 1e5 == pytest.approx(k["media_spend"])
    assert sum(r["contribution"] for r in rows) == pytest.approx(k["incremental_contribution"])
    assert sum(r["incremental_policies"] for r in rows) == pytest.approx(k["incremental_policies"])


def test_attribution_is_not_reported_as_zero_where_it_is_not_collected():
    rows = {r["channel_id"]: r for r in client.get("/api/channels").json()["channels"]}
    assert rows["tv"]["attributed_policies"] is None and rows["tv"]["attributed_cac"] is None
    assert rows["google"]["attributed_policies"] > 0


def test_product_without_history_is_not_scored_as_zero_growth():
    row = {"product_id": "X", "name": "X", "growth": None, "contribution_per_policy": 3500,
           "romi": None, "search_growth": None}
    out = scoring.product_scores([row])[0]
    assert "No data for: demand growth, marketing efficiency, search interest." in out["reason"]


def test_products_without_an_earlier_year_report_no_growth():
    rows = client.get("/api/products", params={"end": "2024-06-30"}).json()["products"]
    assert rows and all(r["growth"] is None for r in rows)


def test_channel_curves_come_from_the_backend():
    body = client.get("/api/channels").json()
    points = body["curve_points"]
    assert [p["share"] for p in points][:3] == [0.0, 0.05, 0.1] and len(points) == 41
    assert points[0]["tv"] == 0 and points[20]["tv"] > points[10]["tv"] > 0


def test_end_before_start_is_refused():
    r = client.get("/api/overview", params={"start": "2025-06-01", "end": "2025-01-01"})
    assert r.status_code == 422 and "end date" in r.json()["detail"]


def test_increase_with_a_losing_next_rupee_says_so():
    items = client.get("/api/recommendations").json()["items"]
    plan = client.post("/api/optimize", json={}).json()["channels"]
    losing = [c["name"] for c in plan if c["action"] == "Increase" and c["marginal_romi_after"] < -0.005]
    assert losing
    # Break-even (shown as +0%) must not be called a loss.
    for c in plan:
        if c["action"] == "Increase" and c["marginal_romi_after"] >= -0.005:
            item = next(i for i in items if i["title"].startswith(f"Increase {c['name']} "))
            assert "total budget is fixed" not in item["why"]
    for name in losing:
        item = next(i for i in items if i["title"].startswith(f"Increase {name} "))
        assert item["confidence"] != "high" and "total budget is fixed" in item["why"]


def test_product_suggestion_has_no_made_up_confidence():
    last = client.get("/api/recommendations").json()["items"][-1]
    assert last["confidence"] == "not assessed"


def test_meta_says_how_fresh_the_data_is():
    m = client.get("/api/meta").json()
    assert m["data_through"] == m["date_max"] and m["metrics"]["romi"]["label"] == "ROMI"
