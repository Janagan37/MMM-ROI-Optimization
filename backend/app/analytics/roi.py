"""Incremental contribution, CAC and ROMI.

contribution per policy = avg premium * (margin - commission rate)
ROMI = (incremental contribution - media spend) / media spend
Commissions are sales-linked, so they reduce contribution and are never part of media spend.
"""
import numpy as np
import pandas as pd

from ..config import DEFAULT_MARGIN
from .data import Filters, fetch, names
from .metrics import cac, romi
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


def avg_weekly_reach(mk: pd.DataFrame, by: str) -> pd.Series:
    """Reach cannot be added across weeks (the same people are reached again), so average it."""
    return mk.groupby([by, "week_start"]).reach.sum(min_count=1).groupby(level=0).mean()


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
    out["avg_weekly_reach"] = avg_weekly_reach(mk, by)
    spend = out.spend_lakh.astype(float) * LAKH
    div = lambda a, b: a / b.replace(0, np.nan)
    out["romi"] = romi(out.contribution, spend)
    out["incremental_cac"] = cac(spend, out.incremental_policies)
    out["attributed_cac"] = cac(spend, out.attributed_policies.astype(float))
    out["ctr"] = div(out.clicks.astype(float), out.impressions.astype(float))
    out["lead_to_application"] = div(out.applications.astype(float), out.leads.astype(float))
    return out.sort_values("spend_lakh", ascending=False)


KPIS = ("policies", "premium", "commission", "media_spend", "incremental_policies",
        "incremental_contribution", "romi", "incremental_cac")


def totals(f: Filters, run: dict, margin: float = DEFAULT_MARGIN) -> dict:
    """The headline figures for a selection. All None when nothing was sold in it, never zeros."""
    sales = fetch("fact_sales_weekly", f)
    if sales.empty:
        return dict.fromkeys(KPIS)
    perf = performance(f, run, "channel_id", margin)
    measured = not perf.empty
    spend = float(perf.spend_lakh.sum()) * LAKH if measured else None
    policies = float(perf.incremental_policies.sum()) if measured else None
    contribution = float(perf.contribution.sum()) if measured else None
    return {
        "policies": int(sales.policies_issued.sum()), "premium": float(sales.premium.sum()),
        "commission": float(sales.commission.sum()), "media_spend": spend,
        "incremental_policies": policies, "incremental_contribution": contribution,
        "romi": romi(contribution, spend) if measured else None,
        "incremental_cac": cac(spend, policies) if measured else None,
    }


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
        band = lambda m: romi(r.contribution * m, spend)
        own = r.to_dict()
        # Offline channels have no clicks and no platform attribution: not zero, not applicable.
        if pd.isna(r.clicks) and not r.attributed_policies:
            own["attributed_policies"] = own["attributed_cac"] = None
        rows.append({"channel_id": cid, "name": names_[cid], **own,
                     "romi_low": band(lo), "romi_high": band(hi),
                     "marginal_romi": float(gain * unit / (step * LAKH) - 1),
                     "contribution_per_policy": unit,
                     "uncertainty": float((ci[cid]["ci_high"] - ci[cid]["ci_low"]) /
                                          max(ci[cid]["estimated"], 1e-9))})
    return rows


def curve_points(run: dict, spend: dict) -> list[dict]:
    """Weekly incremental policies per channel from no spend to twice today's, for drawing."""
    ids = [c["channel_id"] for c in run["curves"]]
    today = np.array([spend[c] for c in ids])
    return [{"share": i / 20, **dict(zip(ids, map(float, response(run["curves"], today * i / 20))))}
            for i in range(41)]


def current_spend(run: dict) -> dict:
    """Average national weekly spend per channel over the last 52 weeks, INR lakh."""
    mk = fetch("fact_marketing_weekly", Filters())
    cut = mk.week_start.max() - pd.Timedelta(weeks=51)
    total = mk[mk.week_start >= cut].groupby("channel_id").spend_lakh.sum() / 52
    return {c["channel_id"]: float(total.get(c["channel_id"], 0)) for c in run["curves"]}


def season_report(sales, marketing, contribution, external) -> list[dict]:
    """One product's average week in tax season, in festival weeks and otherwise.

    What was spent and sold is as recorded. Extra policies are the model's channel effect shared
    out by spend, and include carry-over from earlier weeks' advertising.
    """
    flags = external.groupby("week_start")[["tax_season", "festival"]].max()
    season = pd.Series("Other weeks", index=flags.index)
    season[flags.tax_season == 1] = "Tax season (Jan-Mar)"
    season[flags.festival == 1] = "Festival weeks"

    def weekly(frame, column):
        return frame.groupby("week_start")[column].sum().reindex(flags.index, fill_value=0)

    spend = weekly(marketing, "spend_lakh")
    sold = weekly(sales, "policies_issued")
    extra = weekly(contribution, "incremental_policies")

    rows = []
    for name in ("Tax season (Jan-Mar)", "Festival weeks", "Other weeks"):
        pick = season == name
        if not pick.any():
            continue
        total = float(spend[pick].sum())
        rows.append({
            "season": name, "weeks": int(pick.sum()),
            "spend_lakh": float(spend[pick].mean()), "policies": float(sold[pick].mean()),
            "extra_policies": float(extra[pick].mean()),
            "extra_per_lakh": float(extra[pick].sum()) / total if total else None,
        })
    return rows


def policy_timeline(sales, marketing, contribution, external) -> dict:
    """One product month by month, and each quarter's promotion by channel."""
    if sales.empty:
        return {"monthly": [], "promotions": []}
    month = lambda frame: frame.week_start.dt.to_period("M").astype(str)
    quarter = lambda frame: frame.week_start.dt.to_period("Q").astype(str).str.replace("Q", " Q")

    flags = external.groupby("week_start")[["tax_season", "festival", "gst_exempt"]].max().reset_index()
    first_exempt = flags.week_start[flags.gst_exempt == 1].min()
    events = {}
    for name, group in flags.groupby(month(flags)):
        found = [("Tax season", group.tax_season.max() == 1), ("Festival", group.festival.max() == 1),
                 ("GST exemption starts", bool((group.week_start == first_exempt).any()))]
        events[name] = ", ".join(label for label, yes in found if yes)

    sold = sales.groupby(month(sales)).policies_issued.sum()
    spend = marketing.groupby(month(marketing)).spend_lakh.sum()
    extra = contribution.groupby(month(contribution)).incremental_policies.sum()
    monthly_rows = [{"month": m, "policies": float(v), "spend_lakh": float(spend.get(m, 0)),
                     "extra_policies": float(extra.get(m, 0)), "events": events.get(m, "")}
                    for m, v in sold.items()]

    promo = marketing.groupby([quarter(marketing).rename("quarter"), "channel_id"])[
        ["spend_lakh", "leads", "applications"]].sum()
    promo = promo.join(contribution.groupby(
        [quarter(contribution).rename("quarter"), "channel_id"]).incremental_policies.sum())
    promotions = [{"quarter": q, "channel_id": c, "spend_lakh": float(r.spend_lakh), "leads": int(r.leads),
                   "applications": int(r.applications),
                   "extra_policies": float(np.nan_to_num(r.incremental_policies))}
                  for (q, c), r in promo.iterrows() if r.spend_lakh > 0]
    return {"monthly": monthly_rows, "promotions": promotions}
