"""The one definition of each business metric. Every page and service takes its figures from here."""
import numpy as np
import pandas as pd


# A channel whose 90% interval is this wide against its estimate is "poorly measured".
UNSURE = 0.8


def confidence(uncertainty: float) -> str:
    return "high" if uncertainty < 0.35 else "medium" if uncertainty < UNSURE else "low"


def _ratio(a, b):
    """a / b, with "cannot be calculated" (None, or NaN in a column) instead of 0 or infinity."""
    if isinstance(b, pd.Series):
        return a / b.replace(0, np.nan)
    return a / b if b else None


def romi(contribution, spend):
    """Return on marketing spend: (incremental contribution - media spend) / media spend."""
    return _ratio(contribution - spend, spend)


def cac(spend, policies):
    """Media spend for each policy credited to it."""
    return _ratio(spend, policies)


def _d(label, meaning, evidence):
    return {"label": label, "meaning": meaning, "evidence": evidence}


DEFINITIONS = {
    "policies": _d("New policies", "All policies issued for the chosen dates, product and region. "
                   "Channel and campaign filters do not apply: sales are not recorded by channel.", "recorded"),
    "incremental_policies": _d("Incremental policies", "Policies the model estimates would not have been sold "
                               "without the marketing.", "model estimate"),
    "media_spend": _d("Media spend", "Advertising spend. Sales-linked commission is not included; it is "
                      "taken out of contribution instead.", "recorded"),
    "incremental_contribution": _d("Incremental contribution", "Incremental policies × average premium × "
                                   "(assumed margin − commission rate). First year only.", "model estimate"),
    "romi": _d("ROMI", "(Incremental contribution − media spend) ÷ media spend. +50% means ₹100 spent "
               "brought back ₹150 of contribution.", "model estimate"),
    "incremental_cac": _d("Cost per incremental policy", "Media spend ÷ incremental policies.", "model estimate"),
    "commission": _d("Sales-linked commission", "Commission paid on the policies sold.", "recorded"),
    "margin": _d("Contribution margin", "Premium left after expected claims and servicing, before commission. "
                 "One figure for all products until finance supplies real ones.", "assumption"),
}
