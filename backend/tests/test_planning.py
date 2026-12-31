"""Budget limits, scenarios, sensitivity and the review of recommendations."""
import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def optimize(**body):
    r = client.post("/api/optimize", json=body)
    assert r.status_code == 200, r.text
    return r.json()


def test_poorly_measured_channels_move_by_at_most_a_tenth():
    plan = optimize()
    unsure = [c for c in plan["channels"] if c["low_confidence"]]
    assert unsure and all(abs(c["change"]) <= 0.1 + 1e-6 for c in unsure)
    assert plan["recommended"]["spend_lakh"] == pytest.approx(plan["current"]["spend_lakh"], rel=1e-6)


def test_channel_minimum_and_maximum_are_never_broken():
    plan = optimize(limits={"tv": {"max": 100}, "cinema": {"min": 20}})
    got = {c["channel_id"]: c["recommended_weekly_lakh"] for c in plan["channels"]}
    assert got["tv"] <= 100 + 1e-6 and got["cinema"] >= 20 - 1e-6


def test_limits_that_cannot_be_met_are_refused_with_the_reason():
    r = client.post("/api/optimize", json={"limits": {c: {"max": 1} for c in
                                                      [x["channel_id"] for x in optimize()["channels"]]}})
    assert r.status_code == 422 and "cannot be met" in r.json()["detail"]
    r = client.post("/api/optimize", json={"limits": {"tv": {"min": 9, "max": 1}}})
    assert r.status_code == 422
    assert client.post("/api/optimize", json={"limits": {"nope": {"max": 1}}}).status_code == 422


def test_three_named_scenarios_with_their_allocation_and_confidence():
    plans = optimize()["planning"]
    assert [p["name"] for p in plans] == ["Conservative", "Balanced", "Growth-focused"]
    for p in plans:
        assert p["channels"] and p["incremental_cac"] > 0 and 0 <= p["unsure_spend_share"] <= 1
        assert p["spend_lakh"] == pytest.approx(sum(c["proposed_weekly_lakh"] for c in p["channels"]) * 52)


def test_sensitivity_shows_what_weaker_returns_would_do():
    rows = optimize()["sensitivity"]
    assert [r["returns"] for r in rows] == [-0.25, -0.1, 0, 0.1, 0.25]
    nets = [r["net"] for r in rows]
    assert nets == sorted(nets)


def test_recommendation_carries_its_evidence():
    item = client.get("/api/recommendations").json()["items"][0]
    assert item["key"] and item["proposed_weekly_lakh"] != item["current_weekly_lakh"]
    assert item["policies_change"] is not None and item["contribution_change"] is not None
    assert item["evidence"] and item["risks"]


def test_a_decision_needs_a_name_and_is_kept_with_its_model_run():
    key = client.get("/api/recommendations").json()["items"][0]["key"]
    assert client.post("/api/decisions", json={"key": key, "action": "approve", "name": " "}).status_code == 422
    assert client.post("/api/decisions", json={"key": "nope", "action": "approve", "name": "A"}).status_code == 422
    r = client.post("/api/decisions", json={"key": key, "action": "approve", "name": "Asha", "comment": "ok"})
    assert r.status_code == 200, r.text
    saved = client.get("/api/decisions").json()["decisions"][0]
    assert saved["name"] == "Asha" and saved["action"] == "approve" and saved["run_id"] >= 1
    assert saved["title"] and saved["verified"] is False
    log = client.get("/api/audit").json()["events"][0]
    assert log["actor"] == "Asha" and "approve" in log["action"]


def test_an_increase_below_break_even_says_why():
    plan = client.post("/api/optimize", json={}).json()
    losing = [c for c in plan["channels"] if c["action"] == "Increase" and c["marginal_romi_after"] < -0.005]
    assert all("total budget" in c["reason"] for c in losing)
