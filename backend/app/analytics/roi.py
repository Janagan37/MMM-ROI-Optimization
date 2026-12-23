"""Incremental contribution, CAC and ROMI.

contribution per policy = avg premium * (margin - commission rate)
ROMI = (incremental contribution - media spend) / media spend
Commissions are sales-linked, so they reduce contribution and are never part of media spend.
"""
import numpy as np
import pandas as pd

from ..config import DEFAULT_MARGIN
from .data import Filters, fetch, names
from .optimizer import response

LAKH = 1e5


def unit_economics(f: Filters, margin: float = DEFAULT_MARGIN) -> pd.DataFrame:
    """Per product: average premium and contribution per policy, in INR."""
    s = fetch("fact_sales_weekly", Filters(start=f.start, end=f.end, region=f.region))
    g = s.groupby("product_id")[["policies_issued", "premium", "commission"]].sum()
    g["avg_premium"] = g.premium / g.policies_issued
    g["commission_rate"] = g.commission / g.premium
    g["contribution_per_policy"] = g.avg_premium * (margin - g.commission_rate)
    return g


def performance(f: Filters, run: dict, by: str, margin: float = DEFAULT_MARGIN) -> pd.DataFrame:
    """Spend, activity and modelled incrementality grouped by channel_id, product_id,
    region_id or campaign_id."""
    mk = fetch("fact_marketing_weekly", f)
    co = fetch("fact_contribution", f, run["run_id"])
    econ = unit_economics(f, margin)
    co["contribution"] = co.incremental_policies * co.product_id.map(econ.contribution_per_policy)
    cols = ["spend_lakh", "impressions", "clicks", "reach", "leads", "applications", "attributed_policies"]
    out = mk.groupby(by)[cols].sum(min_count=1)
    out = out.join(co.groupby(by)[["incremental_policies", "contribution"]].sum()).fillna(
        {"incremental_policies": 0, "contribution": 0})
    spend = out.spend_lakh.astype(float) * LAKH
    div = lambda a, b: a / b.replace(0, np.nan)
    out["romi"] = div(out.contribution - spend, spend)
    out["incremental_cac"] = div(spend, out.incremental_policies)
    out["attributed_cac"] = div(spend, out.attributed_policies.astype(float))
    out["ctr"] = div(out.clicks.astype(float), out.impressions.astype(float))
    out["lead_to_application"] = div(out.applications.astype(float), out.leads.astype(float))
    return out.sort_values("spend_lakh", ascending=False)


def channel_detail(f: Filters, run: dict, margin: float = DEFAULT_MARGIN) -> list[dict]:
    """Channel performance plus uncertainty and the return on the next rupee."""
    perf = performance(f, run, "channel_id", margin)
    ci = {r["channel_id"]: r for r in run["report"]["recovery"]}
    econ = unit_economics(f, margin)
    co = fetch("fact_contribution", f, run["run_id"])
    weekly = current_spend(run)
    names_ = names("dim_channel", "channel_id")
    rows = []
    for cid, r in perf.iterrows():
        mix = co[co.channel_id == cid].groupby("product_id").incremental_policies.sum()
        unit = float((mix * econ.contribution_per_policy.reindex(mix.index)).sum() / mix.sum()) if mix.sum() else 0
        curve = next(c for c in run["curves"] if c["channel_id"] == cid)
        s = weekly[cid]
        step = max(s * 0.01, 0.01)
        gain = response([curve], np.array([s + step]))[0] - response([curve], np.array([s]))[0]
        lo, hi = (ci[cid][k] / ci[cid]["estimated"] if ci[cid]["estimated"] > 0 else 0
                  for k in ("ci_low", "ci_high"))
        spend = float(r.spend_lakh) * LAKH
        band = lambda m: (r.contribution * m - spend) / spend if spend else None
        rows.append({"channel_id": cid, "name": names_[cid], **r.to_dict(),
                     "romi_low": band(lo), "romi_high": band(hi),
                     "marginal_romi": float(gain * unit / (step * LAKH) - 1),
                     "contribution_per_policy": unit,
                     "uncertainty": float((ci[cid]["ci_high"] - ci[cid]["ci_low"]) /
                                          max(ci[cid]["estimated"], 1e-9))})
    return rows


def current_spend(run: dict) -> dict:
    """Average national weekly spend per channel over the last 52 weeks, INR lakh."""
    mk = fetch("fact_marketing_weekly", Filters())
    cut = mk.week_start.max() - pd.Timedelta(weeks=51)
    total = mk[mk.week_start >= cut].groupby("channel_id").spend_lakh.sum() / 52
    return {c["channel_id"]: float(total.get(c["channel_id"], 0)) for c in run["curves"]}
