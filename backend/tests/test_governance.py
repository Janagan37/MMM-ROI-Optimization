"""Data quality, model versions, experiments and access control."""
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.analytics import quality
from app.main import app
from app.model.panel import _residual

client = TestClient(app)


def get(path, **params):
    r = client.get(f"/api/{path}", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def marketing(**change):
    base = pd.DataFrame({"week_start": pd.date_range("2025-01-06", periods=10, freq="W-MON"),
                         "region_id": "S", "channel_id": "tv", "campaign_id": "c", "spend_lakh": 10.0,
                         "reach": 100.0})
    return base.assign(**change)


def status(checks, name):
    return next(c for c in checks if c["check"] == name)["status"]


def test_clean_data_passes():
    checks = quality.marketing_checks(marketing(), today=pd.Timestamp("2025-03-17"))
    assert {c["status"] for c in checks} == {"Passed"}


def test_each_problem_is_reported_with_its_effect():
    bad = marketing()
    bad.loc[0, "spend_lakh"] = -1
    bad.loc[1, "spend_lakh"] = 9000
    bad.loc[2, "reach"] = np.nan
    bad = pd.concat([bad.drop(index=5), bad.iloc[[3]]])
    checks = quality.marketing_checks(bad, today=pd.Timestamp("2025-12-01"))
    assert status(checks, "Negative spend") == "Failed"
    assert status(checks, "Duplicate rows") == "Failed"
    assert status(checks, "Missing weeks") == "Failed"
    assert status(checks, "Unusual spend") == "Warning"
    assert status(checks, "Missing reach") == "Warning"
    assert status(checks, "Data freshness") == "Warning"
    assert all(c["impact"] and c["detail"] for c in checks)


def test_data_quality_endpoint():
    d = get("data-quality")
    assert d["checks"] and d["summary"]["Passed"] > 0 and "Failed" in d["summary"]


def test_holdout_feature_uses_only_the_training_weeks():
    y = np.array([[1.0], [2], [3], [40]])
    x = np.array([[1.0], [2], [3], [4]])
    assert _residual(y, [x], stop=3)[:3] == pytest.approx(np.zeros((3, 1)), abs=1e-9)


def test_model_report_has_versions_periods_and_regions():
    d = get("model-performance")
    assert d["versions"] and d["periods"]["train"]["to"] < d["periods"]["test"]["from"]
    assert d["by_region"] and all(0 <= r["test_mape"] < 1 for r in d["by_region"])
    assert d["interval_coverage"]["inside"] <= d["interval_coverage"]["total"]


def test_experiment_plan_then_result():
    body = {"name": "Meta off in East", "channel_id": "meta", "region_id": "E", "start": "2027-01-04",
            "weeks": 6, "person": "Asha"}
    r = client.post("/api/experiments", json=body)
    assert r.status_code == 200, r.text
    e = get("experiments")["experiments"][0]
    assert e["status"] == "Planned" and e["detectable_weekly_loss"] > 0 and e["model_weekly_loss"] > 0
    done = client.post("/api/experiments/result", json={
        "id": e["id"], "measured_weekly_loss": 400, "ci_low": 200, "ci_high": 600, "person": "Asha"})
    assert done.status_code == 200, done.text
    after = get("experiments")["experiments"][0]
    assert after["status"] == "Completed" and after["measured_weekly_loss"] == 400 and after["verdict"]
    assert client.post("/api/experiments", json={**body, "channel_id": "nope"}).status_code == 422
    assert client.post("/api/experiments", json={**body, "weeks": 0}).status_code == 422
    assert client.post("/api/experiments/result", json={
        "id": e["id"], "measured_weekly_loss": 1, "ci_low": 5, "ci_high": 1, "person": "A"}).status_code == 422


def test_with_access_control_on_actions_need_the_right_key(monkeypatch):
    monkeypatch.setenv("APP_USERS", "Meena:approver:approve-key,Vik:viewer:view-key")
    key = get("recommendations")["items"][0]["key"]
    body = {"key": key, "action": "approve", "name": "someone else"}
    post = lambda k: client.post("/api/decisions", json=body, headers={"x-access-key": k} if k else {})
    assert post(None).status_code == 401
    assert post("wrong").status_code == 401
    assert post("view-key").status_code == 403
    assert post("approve-key").status_code == 200
    saved = get("decisions")["decisions"][0]
    assert saved["name"] == "Meena" and saved["verified"] is True
    assert client.get("/api/retention-plan").status_code == 401
    assert client.get("/api/audit").status_code == 401
    assert client.get("/api/whoami", headers={"x-access-key": "view-key"}).json()["role"] == "viewer"
