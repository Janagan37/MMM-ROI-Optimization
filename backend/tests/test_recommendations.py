from app.api.routes import geo_verdict


def test(low, high, model, channel="meta"):
    return {"channel_id": channel, "ci_low": low, "ci_high": high, "model_weekly_loss": model}


test.__test__ = False  # helper, not a test


def test_model_outside_the_measured_range_disagrees():
    assert geo_verdict([test(300, 700, 237)], "meta") == "disagrees"


def test_model_inside_a_clear_effect_agrees():
    assert geo_verdict([test(400, 900, 605)], "meta") == "agrees"


def test_inconclusive_or_missing_test_says_nothing():
    assert geo_verdict([test(-50, 600, 200)], "meta") is None
    assert geo_verdict([test(300, 700, 500)], "tv") is None
