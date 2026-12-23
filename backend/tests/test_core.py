import numpy as np
import pytest

from app.analytics.optimizer import optimize, response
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
