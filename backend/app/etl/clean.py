"""Cleaning rules for raw marketing extracts, plus a function that dirties synthetic data
so the rules have something real to do."""
import numpy as np
import pandas as pd

ALIASES = {"google ads": "google", "adwords": "google", "facebook": "meta", "meta ads": "meta",
           "fb/insta": "meta", "yt": "youtube", "television": "tv", "newspaper": "print",
           "fm radio": "radio", "ooh": "outdoor", "hoarding": "outdoor", "theatre": "cinema"}
KEY = ["week_start", "region_id", "campaign_id"]
RUPEE_THRESHOLD = 10_000  # a single weekly campaign row above this many lakh is a unit error


def dirty_marketing(df: pd.DataFrame, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    raw = df.copy()
    n = len(raw)
    pick = lambda k: rng.choice(n, size=k, replace=False)
    reverse = {v: k for k, v in ALIASES.items()}
    i = pick(n // 100)
    raw.loc[raw.index[i], "channel_id"] = raw["channel_id"].iloc[i].map(lambda c: reverse.get(c, c).title())
    i = pick(12)
    i = i[raw["spend_lakh"].iloc[i].to_numpy() > 0.2]
    raw.loc[raw.index[i], "spend_lakh"] *= 100_000  # entered in rupees
    raw.loc[raw.index[pick(n // 200)], "reach"] = np.nan
    dups = raw.iloc[pick(n // 150)]
    return pd.concat([raw, dups]).sample(frac=1, random_state=seed).reset_index(drop=True)


def clean_marketing(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    df = raw.copy()
    report = {"rows_in": len(df)}
    before = df["channel_id"].copy()
    lowered = df["channel_id"].str.strip().str.lower()
    df["channel_id"] = lowered.replace(ALIASES)
    report["channel_names_normalised"] = int((before != df["channel_id"]).sum())

    df["week_start"] = pd.to_datetime(df["week_start"])
    n = len(df)
    df = df.drop_duplicates(subset=KEY, keep="first")
    report["duplicates_removed"] = n - len(df)

    bad = df["spend_lakh"] > RUPEE_THRESHOLD
    df.loc[bad, "spend_lakh"] /= 100_000
    report["rupee_entries_converted"] = int(bad.sum())
    if (df["spend_lakh"] < 0).any():
        raise ValueError("negative spend in source data; fix at source")
    report["missing_reach_left_null"] = int(df["reach"].isna().sum())
    report["rows_out"] = len(df)
    return df.sort_values(KEY).reset_index(drop=True), report
