import numpy as np
import pandas as pd
import pytest

from app.analytics.optimizer import optimize, response
from app.analytics.roi import policy_timeline, season_report
from app.model.transforms import adstock, saturate


def test_adstock_carries_spend_forward_geometrically():
    assert adstock(np.array([100.0, 0, 0]), 0.5).tolist() == [100, 50, 25]


def test_saturation_is_zero_at_zero_and_has_diminishing_returns():
    y = saturate(np.array([0.0, 10, 20, 30]), 10)
    assert y[0] == 0 and np.all(np.diff(y) > 0) and np.all(np.diff(np.diff(y)) < 0)


CURVES = [{"beta": 1000, "decay": 0.0, "half_sat": 10}, {"beta": 200, "decay": 0.0, "half_sat": 10}]


def test_optimizer_respects_budget_and_bounds_and_favours_stronger_channel():
    alloc = optimize(CURVES, budget=20, lo=[2, 2], hi=[18, 18])
    assert alloc.sum() == pytest.approx(20, abs=1e-6)
    assert np.all(alloc >= 2) and np.all(alloc <= 18)
    assert alloc[0] > alloc[1]
    assert response(CURVES, alloc).sum() >= response(CURVES, np.array([10.0, 10])).sum()


def test_optimizer_rejects_budget_outside_bounds():
    with pytest.raises(ValueError):
        optimize(CURVES, budget=100, lo=[2, 2], hi=[18, 18])


def test_season_report_splits_a_products_weeks_into_tax_festival_and_other():
    weeks = pd.to_datetime(["2025-01-06", "2025-01-13", "2025-10-20", "2025-06-02"])
    external = pd.DataFrame({"week_start": weeks, "tax_season": [1, 1, 0, 0], "festival": [0, 0, 1, 0]})
    sales = pd.DataFrame({"week_start": weeks, "policies_issued": [100, 200, 90, 60]})
    marketing = pd.DataFrame({"week_start": weeks, "spend_lakh": [4.0, 6.0, 0.0, 2.0]})
    contribution = pd.DataFrame({"week_start": weeks, "incremental_policies": [20.0, 30.0, 5.0, 8.0]})

    rows = season_report(sales, marketing, contribution, external)

    assert [r["season"] for r in rows] == ["Tax season (Jan-Mar)", "Festival weeks", "Other weeks"]
    assert rows[0] == {"season": "Tax season (Jan-Mar)", "weeks": 2, "spend_lakh": 5.0,
                       "policies": 150.0, "extra_policies": 25.0, "extra_per_lakh": 5.0}
    assert rows[1]["extra_per_lakh"] is None   # nothing spent, so there is no rate
    assert rows[2]["policies"] == 60.0


def test_season_report_leaves_out_seasons_with_no_weeks():
    week = pd.to_datetime(["2025-06-02"])
    rows = season_report(
        pd.DataFrame({"week_start": week, "policies_issued": [60]}),
        pd.DataFrame({"week_start": week, "spend_lakh": [2.0]}),
        pd.DataFrame({"week_start": week, "incremental_policies": [8.0]}),
        pd.DataFrame({"week_start": week, "tax_season": [0], "festival": [0]}),
    )
    assert [r["season"] for r in rows] == ["Other weeks"]


def test_policy_timeline_sums_each_month_and_each_quarters_channels():
    weeks = pd.to_datetime(["2025-09-15", "2025-09-22", "2025-10-20"])
    external = pd.DataFrame({"week_start": weeks, "tax_season": [0, 0, 0], "festival": [0, 0, 1],
                             "gst_exempt": [0, 1, 1]})
    sales = pd.DataFrame({"week_start": weeks, "policies_issued": [100, 110, 130]})
    marketing = pd.DataFrame({"week_start": weeks, "channel_id": ["tv", "tv", "google"],
                              "spend_lakh": [4.0, 6.0, 3.0], "leads": [10, 20, 5],
                              "applications": [2, 4, 1]})
    contribution = pd.DataFrame({"week_start": weeks, "channel_id": ["tv", "tv", "google"],
                                 "incremental_policies": [20.0, 30.0, 9.0]})

    out = policy_timeline(sales, marketing, contribution, external)

    assert out["monthly"] == [
        {"month": "2025-09", "policies": 210.0, "spend_lakh": 10.0, "extra_policies": 50.0,
         "events": "GST exemption starts"},
        {"month": "2025-10", "policies": 130.0, "spend_lakh": 3.0, "extra_policies": 9.0,
         "events": "Festival"},
    ]
    assert out["promotions"] == [
        {"quarter": "2025 Q3", "channel_id": "tv", "spend_lakh": 10.0, "leads": 30,
         "applications": 6, "extra_policies": 50.0},
        {"quarter": "2025 Q4", "channel_id": "google", "spend_lakh": 3.0, "leads": 5,
         "applications": 1, "extra_policies": 9.0},
    ]
