"""Product profit, channel and region detail, retention value and market tracking."""
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.model.retention_plan import segment, value_of_contact

client = TestClient(app)


def get(path, **params):
    r = client.get(f"/api/{path}", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def test_product_profit_is_shown_and_called_provisional():
    for p in get("products")["products"]:
        assert p["net_contribution"] == pytest.approx(p["incremental_contribution"] - p["spend_lakh"] * 1e5)
        assert 0 < p["commission_rate"] < 1 and p["profit_basis"] == "provisional"


def test_channel_detail_adds_up_to_the_channel_total():
    d = get("channel", channel="tv")
    assert sum(r["spend_lakh"] for r in d["regions"]) == pytest.approx(d["summary"]["spend_lakh"])
    assert sum(m["incremental_policies"] for m in d["monthly"]) == pytest.approx(d["summary"]["incremental_policies"])
    assert d["confidence"] in ("high", "medium", "low") and d["action"] and d["quality"]["weeks_with_spend"] > 100
    assert client.get("/api/channel", params={"channel": "nope"}).status_code == 422
    assert client.get("/api/channel").status_code == 422


def test_product_by_region_adds_up():
    rows = get("product-regions", product="FHO")["regions"]
    assert len(rows) > 1 and all(r["policies"] > 0 and r["region"] for r in rows)
    total = next(p for p in get("products")["products"] if p["product_id"] == "FHO")
    assert sum(r["spend_lakh"] for r in rows) == pytest.approx(total["spend_lakh"])


def test_risk_segments():
    assert [segment(x) for x in (0.45, 0.30, 0.2, 0.15, 0.1)] == ["High", "High", "Medium", "Medium", "Low"]


def test_value_of_a_contact_is_saved_contribution_less_its_cost():
    v = value_of_contact(0.30, 0.20, premium=10_000, margin=0.38, cost=50)
    assert v == {"premium_at_risk": 3000, "retention_value": pytest.approx(380), "net_value": pytest.approx(330)}


def test_contact_order_follows_value_not_risk_alone():
    d = get("retention-plan", size=1000, contact_cost=50)
    priority = d["priority"]
    assert [c["net_value"] for c in priority] == sorted((c["net_value"] for c in priority), reverse=True)
    assert priority[0]["reasons"] and {s["segment"] for s in d["segments"]} == {"High", "Medium", "Low"}
    assert sum(s["customers"] for s in d["segments"]) == d["due"]
    dear = get("retention-plan", size=1000, contact_cost=10_000)
    assert dear["worth_contacting"] < d["worth_contacting"]


def test_competitor_facts_have_status_dates_and_never_an_invented_date():
    facts = get("competitors")["facts"]
    assert all(f["status"] in ("Verified", "Needs review", "Unavailable") for f in facts)
    assert all(f["published"] is None and f["discovered"] == f["accessed"] for f in facts)
    assert all(f["status"] == "Unavailable" for f in facts if f["verification"] in ("Unavailable", "Not collected"))


def test_a_review_changes_the_status_and_is_logged():
    fact = get("competitors")["facts"][0]
    r = client.post("/api/reviews", json={"key": fact["key"], "status": "Verified", "name": "Ravi"})
    assert r.status_code == 200, r.text
    after = next(f for f in get("competitors")["facts"] if f["key"] == fact["key"])
    assert after["status"] == "Verified" and after["reviewer"] == "Ravi" and after["reviewed_at"]
    assert client.post("/api/reviews", json={"key": "nope", "status": "Verified", "name": "R"}).status_code == 422


def test_each_outside_factor_states_source_range_and_confidence():
    for f in get("external")["factors"]:
        assert f["source"] and f["from"] < f["to"] and f["confidence"] and f["component"]


def test_sentiment_states_its_sample():
    s = get("trends")["sentiment"]
    assert s["sample"] == s["positive"] + s["neutral"] + s["negative"] > 0
    assert sum(m["posts"] for m in s["monthly"]) == s["sample"] and s["sources"]
