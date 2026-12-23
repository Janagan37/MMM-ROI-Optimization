"""The last test runs against the local database; needs `python -m app.pipeline churn` first."""
import pytest
from fastapi.testclient import TestClient
from sklearn.metrics import roc_auc_score

from app.main import app
from app.model.churn import analyse
from app.synth.renewals import generate_renewals


@pytest.fixture(scope="module")
def data():
    return generate_renewals(seed=5)


@pytest.fixture(scope="module")
def report(data):
    return analyse(data[0], data[1])


def test_synthetic_retention_is_in_the_publicly_reported_range(data):
    policies, truth = data
    assert 0.83 < policies.renewed.mean() < 0.89
    assert len(policies) == len(truth) and policies.policy_id.is_unique
    assert not {"TRUEV", "DELITE"} & set(policies.product_id)


def test_model_ranks_leavers_nearly_as_well_as_the_true_probabilities(data, report):
    policies, truth = data
    best_possible = roc_auc_score(~policies.renewed, truth.p_leave)
    assert report["test_auc"] > best_possible - 0.02
    deciles = report["risk_deciles"]
    assert deciles[0]["actual"] > 3 * deciles[-1]["actual"]


def test_model_recovers_the_known_effect_of_each_driver(report):
    for d in report["drivers"]:
        assert d["effect"] == pytest.approx(d["true_effect"], abs=max(0.02, 0.3 * abs(d["true_effect"]))), d
    assert report["drivers"][0]["effect"] >= report["drivers"][-1]["effect"]


def test_each_action_retains_customers(report):
    assert report["actions"] and all(a["customers_kept"] > 0 for a in report["actions"])


def test_endpoint_returns_the_stored_report():
    r = TestClient(app).get("/api/churn")
    assert r.status_code == 200, r.text
    assert r.json()["drivers"] and r.json()["by_product"]
