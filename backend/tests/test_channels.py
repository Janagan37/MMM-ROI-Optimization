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
