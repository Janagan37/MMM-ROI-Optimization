"""Checks on the data the model learns from, each with what it would do to the results."""
import pandas as pd

UNUSUAL = 20          # a row this many times its channel's typical spend is worth a look
STALE_WEEKS = 8


def _check(name, bad, impact, detail_ok, detail_bad, level="Failed"):
    return {"check": name, "status": level if bad else "Passed",
            "detail": detail_bad if bad else detail_ok, "impact": impact}


def marketing_checks(mk: pd.DataFrame, today: pd.Timestamp) -> list[dict]:
    weeks = pd.DatetimeIndex(mk.week_start)
    expected = pd.date_range(weeks.min(), weeks.max(), freq="7D")
    missing = len(expected.difference(weeks.unique()))
    duplicates = int(mk.duplicated(["week_start", "region_id", "campaign_id"]).sum())
    negative = int((mk.spend_lakh < 0).sum())
    typical = mk.groupby("channel_id").spend_lakh.transform("median")
    unusual = int(((typical > 0) & (mk.spend_lakh > UNUSUAL * typical)).sum())
    reach = int(mk.reach.isna().sum())
    odd = int(((weeks.day_of_week != 0) | (weeks > today)).sum())
    age = (today - weeks.max()).days // 7
    return [
        _check("Duplicate rows", duplicates, "Spend would be counted twice and channel returns understated.",
               "No repeated week, region and campaign.", f"{duplicates} repeated rows."),
        _check("Missing weeks", missing, "Carry-over from earlier advertising is computed wrongly after a gap.",
               "Every week between the first and last is present.", f"{missing} weeks have no rows."),
        _check("Dates", odd, "Rows would be placed in the wrong week or season.",
               "All dates are Mondays and none is in the future.", f"{odd} rows are off-week or future-dated."),
        _check("Negative spend", negative, "The response curves cannot use negative spend.",
               "No negative spend.", f"{negative} rows are below zero."),
        _check("Unusual spend", unusual, "A data-entry error here can bend a channel's response curve.",
               f"No row is over {UNUSUAL} times its channel's typical spend.",
               f"{unusual} rows are over {UNUSUAL} times their channel's typical spend.", "Warning"),
        _check("Missing reach", reach, "Affects the reach figures only; the model does not use reach.",
               "Reach is present on every row.", f"{reach} of {len(mk)} rows have no reach.", "Warning"),
        _check("Data freshness", age > STALE_WEEKS, "Recommendations may not reflect current conditions.",
               f"Latest week is {age} weeks old.", f"Latest week is {age} weeks old.", "Warning"),
    ]


def sales_checks(sales: pd.DataFrame, products: set, regions: set) -> list[dict]:
    bad = int((sales.policies_issued < 0).sum() + (sales.premium < 0).sum())
    unmapped = sorted((set(sales.product_id) - products) | (set(sales.region_id) - regions))
    return [
        _check("Invalid policy records", bad, "Policy totals and contribution would be wrong.",
               "No negative policy counts or premiums.", f"{bad} invalid values."),
        _check("Unmapped products or regions", unmapped, "These sales would drop out of every breakdown.",
               "Every sale maps to a known product and region.", f"Unknown: {', '.join(unmapped)}."),
    ]
