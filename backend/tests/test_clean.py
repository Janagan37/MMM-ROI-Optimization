from app.etl.clean import clean_marketing, dirty_marketing
from app.synth.generate import generate


def test_cleaning_reverses_injected_data_quality_problems():
    original = generate(seed=5)["marketing"]
    cleaned, report = clean_marketing(dirty_marketing(original, seed=1))
    assert len(cleaned) == len(original)
    assert abs(cleaned["spend_lakh"].sum() / original["spend_lakh"].sum() - 1) < 1e-4
    assert set(cleaned["channel_id"]) == set(original["channel_id"])
    assert report["duplicates_removed"] > 0 and report["rupee_entries_converted"] > 0
