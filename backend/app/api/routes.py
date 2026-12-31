import hashlib
from typing import Annotated

import numpy as np
import pandas as pd
import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from .. import auth, store
from ..analytics import (ai, budget, campaign, insights, market, metrics, roi, scoring)
from ..analytics.data import Filters, NotReady, fetch, latest_run, names
from ..config import DEFAULT_MARGIN
from ..db import query
from ..analytics.optimizer import response
from ..model.retention_plan import plan
from ..synth.renewals import generate_renewals
from .util import clean

router = APIRouter(prefix="/api")
F = Annotated[Filters, Depends()]
Margin = Annotated[float, Query(gt=0.15, le=0.9)]


@router.get("/meta")
def meta():
    dates = query("SELECT min(week_start) AS a, max(week_start) AS b FROM mi.fact_sales_weekly").iloc[0]
    run = latest_run()
    opts = lambda t, k: [{"id": i, "name": n} for i, n in sorted(names(t, k).items(), key=lambda x: x[1])]
    return clean({
        "date_min": dates.a.isoformat(), "date_max": dates.b.isoformat(),
        "regions": opts("dim_region", "region_id"), "channels": opts("dim_channel", "channel_id"),
        "products": opts("dim_product", "product_id"),
        "campaigns": query("SELECT campaign_id AS id, channel_id, product_id FROM mi.dim_campaign "
                           "ORDER BY campaign_id").to_dict("records"),
        "default_margin": DEFAULT_MARGIN, "run_id": run["run_id"],
        "trained_at": run["created_at"].isoformat(), "data_class": "synthetic",
        "data_through": dates.b.isoformat(), "metrics": metrics.DEFINITIONS,
    })


def monthly(df: pd.DataFrame, cols: list[str], by: str | None = None):
    keys = [df.week_start.dt.to_period("M").astype(str).rename("month")]
    if by:
        keys.append(df[by])
    return df.groupby(keys)[cols].sum()


@router.get("/overview")
def overview(f: F, margin: Margin = DEFAULT_MARGIN):
    run = latest_run()
    sales = fetch("fact_sales_weekly", f)
    decomp = fetch("fact_decomposition", f, run["run_id"])
    weeks = max(decomp.week_start.nunique(), 1)
    comparison, notes = insights.compare(f, run, margin)
    empty = sales.empty
    return clean({
        "kpis": roi.totals(f, run, margin),
        "comparison": comparison, "insights": notes,
        "monthly": [] if empty else monthly(sales, ["policies_issued", "premium"]),
        "drivers": {} if empty else (decomp.groupby("component").policies.sum() / weeks).to_dict(),
    })


@router.get("/sales")
def sales_history(f: F):
    s = fetch("fact_sales_weekly", f)
    mk = fetch("fact_marketing_weekly", f)
    month_of_year = s.groupby([s.week_start.dt.month, s.week_start]).policies_issued.sum()
    season = month_of_year.groupby(level=0).mean()
    weekly = s.groupby("week_start").policies_issued.sum().to_frame().join(
        mk.groupby("week_start")[["spend_lakh", "leads"]].sum())
    return clean({
        "weekly": weekly,
        "yearly": s.groupby(s.week_start.dt.year.rename("year")).agg(
            policies_issued=("policies_issued", "sum"), weeks=("week_start", "nunique")),
        "by_region": s.groupby("region_id").policies_issued.sum().to_dict(),
        "season_index": [{"month": int(m), "index": float(v / season.mean())} for m, v in season.items()],
        "spend_sales_correlation": weekly.spend_lakh.corr(weekly.policies_issued),
    })


def product_rows(f: Filters, run: dict, margin: float) -> list[dict]:
    s = fetch("fact_sales_weekly", Filters(region=f.region, product=f.product, end=f.end))
    last = s.week_start.max()
    window = lambda a, b: s[(s.week_start > last - pd.Timedelta(weeks=a)) &
                            (s.week_start <= last - pd.Timedelta(weeks=b))].groupby("product_id").policies_issued.sum()
    # A year against a year: with less than a full earlier year there is no growth figure.
    full = s[s.week_start <= last - pd.Timedelta(weeks=52)].week_start.nunique() >= 52
    growth = window(52, 0) / window(104, 52) - 1 if full else pd.Series(dtype=float)
    cur = fetch("fact_sales_weekly", f).groupby("product_id")[["policies_issued", "premium"]].sum()
    perf = roi.performance(f, run, "product_id", margin)
    econ = roi.unit_economics(f, margin)
    _, kw = market.keywords()
    info = query("SELECT * FROM mi.dim_product").set_index("product_id")
    rows = []
    for pid, r in cur.iterrows():
        p = perf.loc[pid] if pid in perf.index else None
        rows.append({
            "product_id": pid, **info.loc[pid].to_dict(), "policies": int(r.policies_issued),
            "premium": float(r.premium), "growth": growth.get(pid),
            "contribution_per_policy": float(econ.contribution_per_policy[pid]),
            "spend_lakh": float(p.spend_lakh) if p is not None else 0,
            "incremental_policies": float(p.incremental_policies) if p is not None else 0,
            "incremental_contribution": float(p.contribution) if p is not None else 0,
            "net_contribution": float(p.contribution - p.spend_lakh * roi.LAKH) if p is not None else 0,
            "commission_rate": float(econ.commission_rate[pid]), "profit_basis": "provisional",
            "romi": float(p.romi) if p is not None and pd.notna(p.romi) else None,
            "search_growth": kw.get(market.PRODUCT_KEYWORD.get(pid)),
        })
    return sorted(rows, key=lambda x: -x["policies"])


@router.get("/products")
def products(f: F, margin: Margin = DEFAULT_MARGIN):
    run = latest_run()
    rows = product_rows(f, run, margin)
    s = fetch("fact_sales_weekly", f)
    mk = fetch("fact_marketing_weekly", f)
    info = query("SELECT * FROM mi.dim_product").to_dict("records")
    return clean({
        "products": rows, "catalogue": info, "scores": scoring.product_scores(rows),
        "weights": scoring.PRODUCT_WEIGHTS, "anchors": scoring.ANCHORS,
        "monthly": monthly(s, ["policies_issued"], "product_id"),
        "channel_mix": mk.groupby(["product_id", "channel_id"]).spend_lakh.sum(),
        "region_sales": s.groupby(["product_id", "region_id"]).policies_issued.sum(),
    })


@router.get("/channels")
def channels(f: F, margin: Margin = DEFAULT_MARGIN):
    run = latest_run()
    mk = fetch("fact_marketing_weekly", f)
    rows = roi.channel_detail(f, run, margin)
    return clean({
        "channels": rows, "scores": scoring.channel_scores(rows), "weights": scoring.CHANNEL_WEIGHTS,
        "anchors": scoring.ANCHORS, "monthly_spend": monthly(mk, ["spend_lakh"], "channel_id"),
        "curves": run["curves"], "current_weekly_lakh": (spend := roi.current_spend(run)),
        "curve_points": roi.curve_points(run, spend),
    })


@router.get("/channel")
def channel_view(f: F, margin: Margin = DEFAULT_MARGIN):
    run = latest_run()
    known = names("dim_channel", "channel_id")
    if f.channel not in known:
        raise HTTPException(422, "choose a channel")
    rows = roi.channel_detail(f, run, margin)
    if not rows:
        return {"summary": None}
    summary = rows[0]
    mk = fetch("fact_marketing_weekly", f)
    co = fetch("fact_contribution", f, run["run_id"])
    month = monthly(mk, ["spend_lakh"]).join(monthly(co, ["incremental_policies"])).fillna(0)
    plan = budget.plan(run, 100, 30, margin)
    move = next(c for c in plan["channels"] if c["channel_id"] == f.channel)
    every = fetch("fact_marketing_weekly", Filters(channel=f.channel))
    return clean({
        "name": known[f.channel], "summary": summary, "monthly": month,
        "regions": region_rows(f, run, margin), "confidence": metrics.confidence(summary["uncertainty"]),
        "action": f"{move['action']} ({move['change']:+.0%} at today's total budget)",
        "quality": {"weeks_with_spend": int(every.week_start.nunique()),
                    "rows": int(len(every)), "rows_without_reach": int(every.reach.isna().sum())},
    })


def region_rows(f: Filters, run: dict, margin: float) -> list[dict]:
    perf = roi.performance(f, run, "region_id", margin)
    sold = fetch("fact_sales_weekly", f).groupby("region_id").policies_issued.sum()
    region = names("dim_region", "region_id")
    return [{"region_id": i, "region": region[i], "policies": int(sold.get(i, 0)),
             "spend_lakh": float(r.spend_lakh), "incremental_policies": float(r.incremental_policies),
             "contribution": float(r.contribution), "romi": r.romi, "incremental_cac": r.incremental_cac}
            for i, r in perf.iterrows()]


@router.get("/product-regions")
def product_regions(f: F, margin: Margin = DEFAULT_MARGIN):
    if not f.product:
        raise HTTPException(422, "choose a product")
    f.channel = f.campaign = None
    return clean({"regions": region_rows(f, latest_run(), margin)})


@router.get("/roi")
def roi_view(f: F, margin: Margin = DEFAULT_MARGIN):
    run = latest_run()
    co = fetch("fact_contribution", f, run["run_id"])
    campaigns = roi.performance(f, run, "campaign_id", margin)
    return clean({
        "channels": roi.channel_detail(f, run, margin),
        "monthly_incremental": monthly(co, ["incremental_policies"], "channel_id"),
        "campaigns": campaigns.head(25), "regions": roi.performance(f, run, "region_id", margin),
        "experiments": run["report"]["experiments"], "margin": margin,
    })


def competitor_facts() -> list[dict]:
    facts = query("SELECT insurer, product, topic, detail, source_url, accessed, verification "
                  "FROM mi.competitor_fact ORDER BY insurer, id")
    latest = {}
    for e in store.events("review"):   # newest first
        latest.setdefault(e["subject"], e)
    out = []
    for f in facts.to_dict("records"):
        key = hashlib.sha1(f"{f['insurer']}|{f['topic']}|{f['detail']}".encode()).hexdigest()[:12]
        found = f["accessed"].isoformat() if pd.notna(f["accessed"]) else None
        review = latest.get(key)
        status = (review["action"] if review else
                  "Unavailable" if f["verification"] in ("Unavailable", "Not collected") else
                  "Verified" if f["verification"].lower().startswith("verified") else "Needs review")
        out.append({**f, "accessed": found, "discovered": found, "published": None, "key": key,
                    "status": status, "reviewer": review["actor"] if review else None,
                    "reviewed_at": review["at"][:10] if review else None,
                    "review_note": review["comment"] if review else None})
    return out


@router.get("/competitors")
def competitors():
    return clean({"facts": competitor_facts()})


@router.get("/external")
def external(f: F):
    run = latest_run()
    decomp = fetch("fact_decomposition", f, run["run_id"])
    ext = fetch("fact_external_weekly", f)
    wide = decomp.groupby(["week_start", "component"]).policies.sum().unstack()
    flags = ext.groupby("week_start")[["tax_season", "festival", "gst_exempt"]].max()

    def mean_when(comp, flag=None, value=1):
        if comp not in wide:
            return None
        series = wide[comp] if flag is None else wide.loc[flags[flag] == value, comp]
        return series.mean() if len(series) else None

    before, after = mean_when("price and GST", "gst_exempt", 0), mean_when("price and GST", "gst_exempt")
    ec = ext.groupby("week_start")[["price_index", "competitor_index", "search_interest",
                                    "medical_inflation_pct"]].mean()
    span = {"from": ext.week_start.min(), "to": ext.week_start.max()} if len(ext) else {"from": None, "to": None}
    about = lambda component, source: {
        "component": component, "source": source, **span, "availability": "Available (synthetic)",
        "confidence": "Not estimated: the model gives no interval for outside factors"}
    return clean({
        "monthly": monthly(decomp, ["policies"], "component"),
        "factors": [
            {**about("tax season", "Calendar flag in the weekly data"), "factor": "Tax season (Jan-Mar)", "weekly_policies": mean_when("tax season", "tax_season"),
             "note": "Average extra policies per tax-season week, after annual seasonality."},
            {**about("festivals", "Calendar flag in the weekly data"), "factor": "Festival weeks", "weekly_policies": mean_when("festivals", "festival"),
             "note": "Around Diwali."},
            {**about("price and GST", "Synthetic price index; GST date from public reports"), "factor": "GST exemption and premium revisions", "weekly_policies": None if before is None or after is None else after - before,
             "note": "Change in the price component after 22 Sep 2025 versus before. Rests on few "
                     "price steps, so treat as indicative."},
            {**about("competitors", "Synthetic competitor activity index"), "factor": "Competitor activity", "weekly_policies": mean_when("competitors"),
             "note": "Average effect relative to a typical activity level."},
        ],
        "indicators": ec,
        "assumptions": [
            "GST on individual health insurance went from 18% to nil on 22 Sep 2025 (publicly reported; "
            "verify against the CBIC notification).",
            "Synthetic data assumes insurers raised base premium 3% to recover lost input tax credit.",
            "Group health insurance is outside the exemption and is not modelled.",
            "Medical inflation is tracked but left out of the model: it moves too like the trend to separate.",
        ],
    })


@router.get("/season-report")
def season_report(f: F):
    if not f.product:
        raise HTTPException(422, "choose a product")
    f.channel = f.campaign = None   # sales are not recorded by channel
    run = latest_run()
    return clean({"seasons": roi.season_report(
        fetch("fact_sales_weekly", f), fetch("fact_marketing_weekly", f),
        fetch("fact_contribution", f, run["run_id"]), fetch("fact_external_weekly", f))})


@router.get("/policy-history")
def policy_history(f: F):
    if not f.product:
        raise HTTPException(422, "choose a product")
    f.channel = f.campaign = None
    run = latest_run()
    return clean(roi.policy_timeline(
        fetch("fact_sales_weekly", f), fetch("fact_marketing_weekly", f),
        fetch("fact_contribution", f, run["run_id"]), fetch("fact_external_weekly", f)))


@router.get("/trends")
def trends(f: F):
    kw, growth = market.keywords(f.start, f.end)
    p = market.posts(f.start, f.end, f.region)
    themes = p.explode("themes").dropna(subset=["themes"])
    ext = fetch("fact_external_weekly", f)
    return clean({
        "keywords": kw.groupby([kw.week_start.dt.to_period("M").astype(str).rename("month"),
                                "keyword"]).interest.mean(),
        "keyword_growth": sorted(({"keyword": k, "growth": v} for k, v in growth.items()),
                                 key=lambda x: -x["growth"]),
        "insurers": p.groupby("insurer").agg(posts=("body", "size"), net_sentiment=("sentiment", "mean")),
        "themes": themes.groupby("themes").agg(
            posts=("body", "size"), net_sentiment=("sentiment", "mean"),
            negative_share=("sentiment", lambda s: (s < 0).mean())).sort_values("posts", ascending=False),
        "sentiment": {
            "sample": int(len(p)), "positive": int((p.sentiment > 0).sum()),
            "neutral": int((p.sentiment == 0).sum()), "negative": int((p.sentiment < 0).sum()),
            "sources": sorted(p.source.unique()),
            "monthly": [{"month": m, "posts": int(len(g)), "positive": int((g.sentiment > 0).sum()),
                         "neutral": int((g.sentiment == 0).sum()), "negative": int((g.sentiment < 0).sum())}
                        for m, g in p.groupby(p.posted.dt.to_period("M").astype(str))],
        },
        "regional_interest": ext.groupby("region_id").search_interest.mean().to_dict(),
        "sample_posts": p.sort_values("posted", ascending=False).head(12)[
            ["posted", "source", "insurer", "body", "sentiment"]].to_dict("records"),
    })


class Limit(BaseModel):
    min: float | None = Field(None, ge=0, le=100_000)
    max: float | None = Field(None, ge=0, le=100_000)


class PlanRequest(BaseModel):
    budget_pct: float = Field(100, ge=50, le=150)
    flex_pct: float = Field(30, ge=0, le=100)
    margin: float = Field(DEFAULT_MARGIN, gt=0.15, le=0.9)
    limits: dict[str, Limit] = {}
    protect_uncertain: bool = True

    def options(self) -> dict:
        return {"limits": {k: v.model_dump() for k, v in self.limits.items()}, "protect": self.protect_uncertain}


@router.get("/churn")
def churn():
    try:
        rows = query("SELECT report FROM mi.churn_report ORDER BY created_at DESC LIMIT 1")
    except psycopg.errors.UndefinedTable:
        rows = pd.DataFrame()
    if rows.empty:
        raise NotReady("no churn results yet; run: python -m app.pipeline churn")
    return {**rows.report[0], "products": names("dim_product", "product_id")}


@router.get("/retention-plan")
def retention_plan(request: Request, size: Annotated[int, Query(ge=100, le=20_000)] = 5000,
                   margin: Margin = DEFAULT_MARGIN,
                   contact_cost: Annotated[float, Query(ge=0, le=100_000)] = 50):
    auth.require(request, "analyst")   # customer-level rows
    try:
        history = query("SELECT * FROM mi.policy_renewal")
    except psycopg.errors.UndefinedTable:
        history = pd.DataFrame()
    if history.empty:
        raise NotReady("no renewal history yet; run: python -m app.pipeline churn")
    # SYNTHETIC upcoming renewals: a fresh draw whose outcome and contact status are not yet known
    due = generate_renewals(seed=7, n=20_000)[0].drop(columns=["renewed", "contacted"])
    due["policy_id"] = due.policy_id.str.replace("SYN", "DUE")
    return clean({**plan(history, due, size, margin=margin, contact_cost=contact_cost),
                  "products": names("dim_product", "product_id")})


@router.post("/optimize")
def optimize_budget(req: PlanRequest):
    return clean(budget.plan(latest_run(), req.budget_pct, req.flex_pct, req.margin, **req.options()))


class ComparisonRequest(PlanRequest):
    spend: dict[str, Annotated[float, Field(ge=0, le=100_000, allow_inf_nan=False)]]


@router.post("/compare-plan")
def compare_plan(req: ComparisonRequest):
    return clean(budget.compare(latest_run(), req.spend, req.budget_pct, req.flex_pct, req.margin,
                                **req.options()))


class CampaignRequest(BaseModel):
    product_id: str = Field(max_length=20)
    budget_lakh: float = Field(gt=0, le=1_000_000, allow_inf_nan=False)
    weeks: int = Field(ge=1, le=26)
    region_id: str | None = Field(None, max_length=20)
    margin: float = Field(DEFAULT_MARGIN, gt=0.15, le=0.9)


class SummaryRequest(CampaignRequest):
    note: str = Field("", max_length=1000)


def build_campaign(req: CampaignRequest) -> dict:
    return clean(campaign.build(latest_run(), req.product_id, req.budget_lakh, req.weeks, req.margin,
                                req.region_id, competitor_facts(), pd.Timestamp.today().normalize()))


@router.post("/campaign")
def plan_campaign(req: CampaignRequest):
    return build_campaign(req)


@router.get("/campaign/ai")
def campaign_ai():
    """Whether the AI summary is switched on, and the products that can be planned for."""
    sold = set(query("SELECT DISTINCT product_id FROM mi.fact_sales_weekly").product_id)
    return {"enabled": ai.enabled(), "model": ai.MODEL,
            "products": [{"id": i, "name": n} for i, n in names("dim_product", "product_id").items() if i in sold]}


@router.post("/campaign/summary")
def campaign_summary(req: SummaryRequest, request: Request):
    auth.require(request, "analyst", "analyst")
    plan = build_campaign(req)
    if not ai.enabled():
        return {"text": ai.stand_in(plan), "source": "stand-in", "model": None}
    try:
        return {"text": ai.summarise(plan, req.note), "source": "ai", "model": ai.MODEL}
    except ai.Unavailable as e:
        raise HTTPException(503, str(e)) from None
    except RuntimeError as e:
        raise HTTPException(502, str(e)) from None


@router.get("/model")
def model_report():
    run = latest_run()
    return clean({"run_id": run["run_id"], "trained_at": run["created_at"].isoformat(),
                  "curves": run["curves"], "report": run["report"], "channels": names("dim_channel", "channel_id")})


def geo_verdict(experiments: list[dict], channel_id: str) -> str | None:
    """'disagrees' if any geo test puts the model outside the measured range, 'agrees' if a test
    that found a real effect contains it, None when there is no test or it is inconclusive."""
    tests = [e for e in experiments if e["channel_id"] == channel_id]
    if any(not e["ci_low"] <= e["model_weekly_loss"] <= e["ci_high"] for e in tests):
        return "disagrees"
    return "agrees" if any(e["ci_low"] > 0 for e in tests) else None


def recommend(run: dict, margin: float = DEFAULT_MARGIN) -> dict:
    """Recommendations and the evidence for each, all from the optimiser and the model run."""
    plan = budget.plan(run, 100, 30, margin)
    detail = {r["channel_id"]: r for r in roi.channel_detail(Filters(), run, margin)}
    curves = {c["channel_id"]: c for c in run["curves"]}
    recovery = {r["channel_id"]: r for r in run["report"]["recovery"]}
    items = []
    for c in sorted(plan["channels"], key=lambda c: -abs(c["recommended_weekly_lakh"] - c["current_weekly_lakh"])):
        if c["action"] == "Hold":
            continue
        cid = c["channel_id"]
        confidence = c["confidence"]
        next_step = ("Run a geo holdout test before moving budget." if confidence == "low"
                     else "Phase in over 4-6 weeks and monitor actual against predicted.")
        why, risks = c["reason"], []
        verdict = geo_verdict(run["report"]["experiments"], cid)
        if verdict == "disagrees":
            confidence = "low"
            why += " A geo holdout test disagrees with the model for this channel."
            next_step = "Repeat the geo holdout test before moving budget."
            risks.append("The model and a regional test disagree.")
        elif verdict == "agrees":
            why += " A geo holdout test is consistent with the model for this channel."
        if c["action"] == "Increase" and c["marginal_romi_after"] < -0.005:   # shown as -1% or worse
            confidence = "medium" if confidence == "high" else confidence
            why += (" It rises only because the total budget is fixed: the next rupee there still returns "
                    "less than it costs.")
            next_step = "Try a lower total budget before adding money here."
            risks.append("Extra money here loses money at the margin.")
        if c["low_confidence"]:
            risks.append("Poorly measured, so the change is limited to 10%.")
        risks.append("Estimated from synthetic data; real response may differ.")

        weekly = response([curves[cid]] * 2, np.array([c["current_weekly_lakh"], c["recommended_weekly_lakh"]]))
        policies = float(52 * (weekly[1] - weekly[0]))
        contribution = policies * detail[cid]["contribution_per_policy"]
        spend = [52 * x * roi.LAKH for x in (c["current_weekly_lakh"], c["recommended_weekly_lakh"])]
        before = [52 * w * detail[cid]["contribution_per_policy"] for w in weekly]
        r = recovery[cid]
        evidence = [f"Model estimate for {c['name']}: {r['estimated']:,.0f} incremental policies, "
                    f"90% range {r['ci_low']:,.0f} to {r['ci_high']:,.0f}."]
        evidence += [f"Regional holdout {e['id']}: measured {e['measured_weekly_loss']:,.0f} policies a week "
                     f"lost, model expected {e['model_weekly_loss']:,.0f}."
                     for e in run["report"]["experiments"] if e["channel_id"] == cid]
        items.append({
            "key": cid, "title": f"{c['action']} {c['name']} by {abs(c['change']):.0%}", "channel": c["name"],
            "current_weekly_lakh": c["current_weekly_lakh"],
            "proposed_weekly_lakh": c["recommended_weekly_lakh"],
            "policies_change": policies, "contribution_change": contribution,
            "romi_now": metrics.romi(before[0], spend[0]), "romi_after": metrics.romi(before[1], spend[1]),
            "why": why, "confidence": confidence, "next_step": next_step,
            "evidence": evidence, "risks": risks})
    best = scoring.product_scores(product_rows(Filters(), run, margin))[0]
    items.append({"key": f"product-{best['product_id']}", "title": f"Prioritise {best['name']} in campaign planning",
                  "why": f"Top product opportunity score ({best['score']}). {best['reason']}",
                  "confidence": "not assessed", "next_step": "Validate with real CRM and pricing data.",
                  "evidence": ["Score built from demand growth, contribution per policy, marketing return and "
                               "search interest."],
                  "risks": ["One assumed margin for every product, so this ranking is provisional."]})
    gain = plan["recommended"]["net"] - plan["current"]["net"]
    return {"items": items, "yearly_net_gain": gain, "margin": margin,
            "caveat": "Based on synthetic data. Use to review the method, not to move real budget."}


@router.get("/recommendations")
def recommendations(margin: Margin = DEFAULT_MARGIN):
    return clean(recommend(latest_run(), margin))
