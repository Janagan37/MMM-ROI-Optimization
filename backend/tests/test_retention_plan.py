"""The endpoint test runs against the local database; needs `python -m app.pipeline churn` first."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.model.retention_plan import needed_per_group, plan
from app.synth.renewals import generate_renewals


@pytest.fixture(scope="module")
def history():
    return generate_renewals(seed=5, n=20_000)[0]


@pytest.fixture(scope="module")
def due():
    return generate_renewals(seed=6, n=8_000)[0].drop(columns=["renewed", "contacted"])


def test_sample_size_matches_the_standard_two_proportion_formula():
    # 20% against 15%, two-sided 5%, 80% power
    assert needed_per_group(0.20, 0.15) == 906


def test_no_expected_effect_means_no_size_can_show_it():
    assert needed_per_group(0.2, 0.2) is None


def test_riskiest_customers_are_split_into_two_comparable_groups(history, due):
    r = plan(history, due, size=2000)
    rows = r["customers"]
    contact = [c for c in rows if c["group"] == "contact"]
    hold = [c for c in rows if c["group"] == "hold back"]
    assert len(contact) == len(hold) == 1000
    assert len({c["policy_id"] for c in rows}) == 2000
    mean = lambda g: sum(c["risk"] for c in g) / len(g)
    assert mean(contact) == pytest.approx(mean(hold), abs=0.002)
    assert min(c["risk"] for c in rows) > r["risk_all_due"]


def test_contact_is_expected_to_keep_customers(history, due):
    r = plan(history, due, size=2000)
    assert 0 < r["risk_contacted"] < r["risk_not_contacted"] < 1
    assert r["expected_kept"] == pytest.approx(1000 * (r["risk_not_contacted"] - r["risk_contacted"]))
    assert r["enough"] == (1000 >= r["needed_per_group"])


def test_endpoint_returns_a_plan():
    r = TestClient(app).get("/api/retention-plan", params={"size": 1000})
    assert r.status_code == 200, r.text
    assert len(r.json()["customers"]) == 1000


@pytest.mark.parametrize("size", [1, 0, 10**7])
def test_endpoint_rejects_sizes_it_cannot_split(size):
    assert TestClient(app).get("/api/retention-plan", params={"size": size}).status_code == 422
