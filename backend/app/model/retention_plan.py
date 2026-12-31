"""Whom to contact before renewal, and whom to hold back so the effect of contact can be measured."""
import math
from statistics import NormalDist

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from .churn import design


def needed_per_group(p_hold: float, p_contact: float, alpha: float = 0.05, power: float = 0.8) -> int | None:
    """Customers needed in each group to detect the difference between two shares (two-sided)."""
    gap = abs(p_hold - p_contact)
    if not gap:
        return None
    z = NormalDist().inv_cdf
    mean = (p_hold + p_contact) / 2
    spread = (z(1 - alpha / 2) * math.sqrt(2 * mean * (1 - mean))
              + z(power) * math.sqrt(p_hold * (1 - p_hold) + p_contact * (1 - p_contact)))
    return math.ceil((spread / gap) ** 2)


def segment(risk: float) -> str:
    return "High" if risk >= 0.30 else "Medium" if risk >= 0.15 else "Low"


def value_of_contact(without: float, with_: float, premium: float, margin: float, cost: float) -> dict:
    """First-year value of contacting one customer: contribution saved, less the cost of the contact."""
    saved = (without - with_) * premium * margin
    return {"premium_at_risk": without * premium, "retention_value": saved, "net_value": saved - cost}


def reasons(c) -> list[str]:
    """What, in this customer's record, the model links with leaving."""
    found = [("claim rejected", c.claim == "rejected"), ("claim partly paid", c.claim == "partly paid"),
             (f"premium up {c.premium_change_pct:.0f}%", c.premium_change_pct > 15),
             ("raised a complaint", c.complaint), ("first renewal", c.tenure_years == 1),
             ("under 30", c.age < 30), ("bought online", c.sales_channel == "online")]
    return [text for text, yes in found if yes] or ["no single factor stands out"]


def plan(history: pd.DataFrame, due: pd.DataFrame, size: int, seed: int = 0,
         margin: float = 0.38, contact_cost: float = 50) -> dict:
    """Takes the `size` riskiest due customers and splits each neighbouring pair between the two groups."""
    model = LogisticRegression(C=10, max_iter=2000).fit(design(history), ~history.renewed.astype(bool))
    risk = lambda frame, contacted: model.predict_proba(design(frame.assign(contacted=contacted)))[:, 1]

    everyone = due.assign(risk=risk(due, False))
    chosen = everyone.nlargest(size - size % 2, "risk").reset_index(drop=True)
    first = np.random.default_rng(seed).integers(0, 2, len(chosen) // 2)
    is_contact = np.column_stack([first, 1 - first]).ravel().astype(bool)
    chosen["group"] = np.where(is_contact, "contact", "hold back")

    target = chosen[is_contact]
    without, with_ = target.risk.to_numpy(), risk(target, True)
    needed = needed_per_group(float(without.mean()), float(with_.mean()))
    columns = ["policy_id", "group", "risk", "product_id", "age", "claim", "premium"]

    after = risk(everyone, True)
    valued = everyone.assign(segment=everyone.risk.map(segment),
                             **value_of_contact(everyone.risk, after, everyone.premium, margin, contact_cost))
    segments = [{"segment": name, "customers": int(len(g)), "risk": float(g.risk.mean()) if len(g) else None,
                 "premium_at_risk": float(g.premium_at_risk.sum()),
                 "worth_contacting": int((g.net_value > 0).sum()),
                 "net_value": float(g.net_value.clip(lower=0).sum())}
                for name in ("High", "Medium", "Low") for g in [valued[valued.segment == name]]]
    first_in_line = valued.nlargest(min(size, 200), "net_value")
    priority = [{**{k: getattr(c, k) for k in ("policy_id", "product_id", "segment", "risk", "premium",
                                                "premium_at_risk", "retention_value", "net_value")},
                 "reasons": ", ".join(reasons(c))} for c in first_in_line.itertuples()]
    return {
        "segments": segments, "priority": priority, "contact_cost": contact_cost, "margin": margin,
        "worth_contacting": int((valued.net_value > 0).sum()),
        "due": int(len(due)),
        "per_group": int(len(target)),
        "needed_per_group": needed,
        "enough": needed is not None and len(target) >= needed,
        "risk_all_due": float(everyone.risk.mean()),
        "risk_not_contacted": float(without.mean()),
        "risk_contacted": float(with_.mean()),
        "expected_kept": float((without - with_).sum()),
        "premium_kept": float(((without - with_) * target.premium.to_numpy()).sum()),
        "customers": chosen[columns].to_dict("records"),
    }
