import pandas as pd

from app.analytics.roi import avg_weekly_reach
from app.etl.clean import ALIASES
from app.model.mmm import DECAY_PRIOR
from app.synth.generate import generate

OFFLINE = {"radio", "outdoor", "cinema"}


def test_radio_outdoor_and_cinema_are_generated_and_modelled():
    data = generate(seed=3)
    marketing = data["marketing"]
    assert OFFLINE <= set(marketing.channel_id) and OFFLINE <= set(data["truth"].channel_id)
    assert OFFLINE <= set(DECAY_PRIOR)
    offline = marketing[marketing.channel_id.isin(OFFLINE)]
    # No clicks or platform attribution exist for these media.
    assert offline.clicks.isna().all() and (offline.attributed_policies == 0).all()
    assert offline.spend_lakh.sum() > 0 and offline.leads.sum() > 0


def test_source_names_for_the_new_channels_are_normalised():
    assert {ALIASES[k] for k in ("fm radio", "ooh", "hoarding", "theatre")} == OFFLINE


def test_reach_is_averaged_per_week_not_added_across_weeks():
    mk = pd.DataFrame({
        "week_start": ["w1", "w1", "w2", "w1", "w2"],
        "channel_id": ["tv", "tv", "tv", "email", "email"],
        "reach": [100, 50, 250, None, None],
    })
    out = avg_weekly_reach(mk, "channel_id")
    assert out["tv"] == 200  # (100 + 50, then 250) over two weeks, not 400
    assert pd.isna(out["email"])
