"""SYNTHETIC policies due for renewal, with known reasons for leaving.

The drivers and their strengths are assumptions chosen to test the method. Only the overall
retention (about 86% by count) is set near a publicly reported figure. Nothing here describes
real customers.
"""
import numpy as np
import pandas as pd

from . import ground_truth as gt
from .catalog import PRODUCTS

# Added to the log-odds of leaving.
BASE = -2.28
WEIGHTS = {
    "premium_change_per_10pct": 0.28,
    "claim_partial": 0.55,
    "claim_rejected": 1.45,
    "complaint": 0.60,
    "first_year": 0.55,
    "under_30": 0.45,
    "online": 0.20,
    "instalment": -0.25,
    "contacted": -0.45,
}


def _features(p: pd.DataFrame) -> dict:
    return {
        "premium_change_per_10pct": p.premium_change_pct / 10,
        "claim_partial": (p.claim == "partly paid"),
        "claim_rejected": (p.claim == "rejected"),
        "complaint": p.complaint,
        "first_year": (p.tenure_years == 1),
        "under_30": (p.age < 30),
        "online": (p.sales_channel == "online"),
        "instalment": p.instalment,
        "contacted": p.contacted,
    }


def true_probability(p: pd.DataFrame) -> np.ndarray:
    z = BASE + sum(WEIGHTS[k] * np.asarray(v, float) for k, v in _features(p).items())
    return 1 / (1 + np.exp(-z))


def generate_renewals(seed: int = 42, n: int = 60_000) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(policies, truth). `truth` holds each policy's real probability of leaving."""
    rng = np.random.default_rng(seed)
    share = np.array([p["share"] for p in PRODUCTS])
    product = rng.choice([p["id"] for p in PRODUCTS], n, p=share / share.sum())
    mean_age = {"YOUNG": 29, "SCRC": 67, "DIAB": 50, "WOMEN": 36}
    age = np.clip(rng.normal([mean_age.get(x, 41) for x in product], 9), 18, 85).round().astype(int)
    premium_of = {p["id"]: p["premium"] for p in PRODUCTS}
    claim = rng.choice(["none", "paid", "partly paid", "rejected"], n, p=[0.80, 0.12, 0.05, 0.03])
    troubled = np.isin(claim, ["partly paid", "rejected"])
    p = pd.DataFrame({
        "policy_id": [f"SYN{i:06d}" for i in range(n)],
        "product_id": product,
        "region_id": rng.choice([r["id"] for r in gt.REGIONS], n),
        "age": age,
        "tenure_years": np.minimum(1 + rng.geometric(0.35, n) - 1, 10),
        "premium": (np.array([premium_of[x] for x in product]) * rng.lognormal(0, 0.2, n)).round(),
        "premium_change_pct": np.clip(rng.normal(9, 9, n), -10, 45).round(1),
        "claim": claim,
        "complaint": rng.random(n) < np.where(troubled, 0.35, 0.03),
        "sales_channel": rng.choice(["agent", "online", "bank"], n, p=[0.7, 0.2, 0.1]),
        "instalment": rng.random(n) < 0.25,
        "contacted": rng.random(n) < 0.5,
    })
    leave = true_probability(p)
    p["renewed"] = rng.random(n) >= leave
    return p, pd.DataFrame({"policy_id": p.policy_id, "p_leave": leave})
