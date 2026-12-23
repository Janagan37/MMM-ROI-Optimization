"""SYNTHETIC public-style posts and keyword interest. Replace with exports from permitted
sources (review platforms' APIs, Google Trends CSV downloads)."""
import numpy as np
import pandas as pd

from . import ground_truth as gt

TEMPLATES = [
    ("Claim was approved quickly and the hospital staff were helpful", 3),
    ("Cashless claim got rejected and support was slow to respond", 3),
    ("Premium increased a lot at renewal this year", 3),
    ("Good coverage for my parents, happy with the senior citizen plan", 2),
    ("Waiting period for pre-existing diabetes is confusing", 2),
    ("Easy online purchase and clear policy documents", 2),
    ("Looking for maternity cover, options are limited and expensive", 1),
    ("Room rent limit was a bad surprise during discharge", 2),
    ("Agent explained benefits well, great experience", 1),
    ("Need cover for OPD and doctor consultations", 1),
    ("Happy that GST removal made my premium cheaper", 1),
    ("Network hospital list near me is poor", 1),
]
SOURCES = ["review site", "social media", "forum"]
INSURERS = ["Star Health", "Care Health", "Niva Bupa", "HDFC ERGO", "ICICI Lombard"]
KEYWORDS = {
    "health insurance": (55, 0.02, 10), "family floater plan": (40, -0.04, 7),
    "senior citizen health insurance": (30, 0.10, 4), "diabetes health insurance": (22, 0.14, 3),
    "maternity insurance": (20, 0.18, 2), "opd cover": (12, 0.35, 1),
    "super top up": (18, 0.12, 6), "80d tax saving": (20, 0.0, 30),
}


def social_posts(weeks: pd.DatetimeIndex, seed: int = 42, n: int = 1500) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    weight = np.array([w for _, w in TEMPLATES], float)
    region = [r["id"] for r in gt.REGIONS]
    share = [r["share"] for r in gt.REGIONS]
    return pd.DataFrame({
        "posted": rng.choice(weeks, n) + pd.to_timedelta(rng.integers(0, 7, n), "D"),
        "region_id": rng.choice(region, n, p=share),
        "source": rng.choice(SOURCES, n),
        "insurer": rng.choice(INSURERS, n, p=[0.36, 0.17, 0.17, 0.16, 0.14]),
        "body": rng.choice([t for t, _ in TEMPLATES], n, p=weight / weight.sum()),
    })


def keyword_interest(weeks: pd.DatetimeIndex, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed + 1)
    years = np.arange(len(weeks)) / 52
    tax = (weeks.month <= 3).astype(float)
    frames = [pd.DataFrame({
        "week_start": weeks, "keyword": k,
        "interest": np.clip(base * (1 + growth) ** years + tax_lift * tax
                            + rng.normal(0, 2.5, len(weeks)), 0, 100).round(1),
    }) for k, (base, growth, tax_lift) in KEYWORDS.items()]
    return pd.concat(frames, ignore_index=True)
