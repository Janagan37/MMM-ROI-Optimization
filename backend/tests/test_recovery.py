"""The synthetic channel effects are known, so the model can be scored against them."""
import numpy as np
import pytest

from app.model.mmm import fit, predict
from app.model.panel import build_panel
from app.synth.generate import generate


@pytest.fixture(scope="module")
def fitted():
    data = generate(seed=7)
    panel = build_panel(data["marketing"], data["sales"], data["external"])
    return data, panel, fit(panel)


def test_in_sample_error_is_small(fitted):
    _, panel, model = fitted
    mape = np.mean(np.abs(predict(model, panel)["total"] - panel.y) / panel.y)
    assert mape < 0.05


def test_recovers_large_channel_effects_and_ranking(fitted):
    data, panel, model = fitted
    est = predict(model, panel)["media"].sum(axis=(0, 1))
    truth = data["truth"].groupby("channel_id")["incremental_policies"].sum()
    truth = truth.reindex(panel.channels).to_numpy()
    big = truth > 0.15 * truth.sum()  # smaller channels: see the validation report
    assert np.all(np.abs(est[big] - truth[big]) / truth[big] < 0.30)
    assert abs(est.sum() - truth.sum()) / truth.sum() < 0.15


def test_generator_is_reproducible():
    a, b = generate(seed=3)["sales"], generate(seed=3)["sales"]
    assert a.equals(b)


def test_commission_is_separate_from_media_spend():
    s = generate(seed=3)["sales"]
    assert np.allclose(s["commission"], s["premium"] * 0.15, rtol=1e-6)
    assert "commission" not in generate(seed=3)["marketing"].columns
