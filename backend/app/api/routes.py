from typing import Annotated

import pandas as pd
import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..analytics import budget, market, roi, scoring
from ..analytics.data import Filters, NotReady, fetch, latest_run, names
from ..config import DEFAULT_MARGIN
from ..db import query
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
    perf = roi.performance(f, run, "channel_id", margin)
    spend = float(perf.spend_lakh.sum()) * roi.LAKH
    contrib = float(perf.contribution.sum())
    decomp = fetch("fact_decomposition", f, run["run_id"])
    weeks = max(decomp.week_start.nunique(), 1)
    return clean({
        "kpis": {
            "policies": int(sales.policies_issued.sum()), "premium": float(sales.premium.sum()),
            "commission": float(sales.commission.sum()), "media_spend": spend,
            "incremental_policies": float(perf.incremental_policies.sum()),
            "incremental_contribution": contrib,
            "romi": contrib / spend - 1 if spend else None,
            "incremental_cac": spend / perf.incremental_policies.sum()
            if perf.incremental_policies.sum() else None,
        },
        "monthly": monthly(sales, ["policies_issued", "premium"]),
        "drivers": (decomp.groupby("component").policies.sum() / weeks).to_dict(),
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
    growth = window(52, 0) / window(104, 52) - 1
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
            "premium": float(r.premium), "growth": float(growth.get(pid, 0)),
            "contribution_per_policy": float(econ.contribution_per_policy[pid]),
            "spend_lakh": float(p.spend_lakh) if p is not None else 0,
            "incremental_policies": float(p.incremental_policies) if p is not None else 0,
            "romi": float(p.romi) if p is not None and pd.notna(p.romi) else -1,
            "search_growth": kw.get(market.PRODUCT_KEYWORD.get(pid), 0),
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
        "curves": run["curves"], "current_weekly_lakh": roi.current_spend(run),
    })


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


@router.get("/competitors")
def competitors():
    facts = query("SELECT insurer, product, topic, detail, source_url, accessed, verification "
                  "FROM mi.competitor_fact ORDER BY insurer, id")
    facts["accessed"] = facts.accessed.map(lambda d: d.isoformat() if pd.notna(d) else None)
    return clean({"facts": facts.to_dict("records")})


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
    return clean({
        "monthly": monthly(decomp, ["policies"], "component"),
        "factors": [
            {"factor": "Tax season (Jan-Mar)", "weekly_policies": mean_when("tax season", "tax_season"),
             "note": "Average extra policies per tax-season week, after annual seasonality."},
            {"factor": "Festival weeks", "weekly_policies": mean_when("festivals", "festival"),
             "note": "Around Diwali."},
            {"factor": "GST exemption and premium revisions", "weekly_policies": None if before is None or after is None else after - before,
             "note": "Change in the price component after 22 Sep 2025 versus before. Rests on few "
                     "price steps, so treat as indicative."},
            {"factor": "Competitor activity", "weekly_policies": mean_when("competitors"),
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
        "regional_interest": ext.groupby("region_id").search_interest.mean().to_dict(),
        "sample_posts": p.sort_values("posted", ascending=False).head(12)[
            ["posted", "source", "insurer", "body", "sentiment"]].to_dict("records"),
    })


class PlanRequest(BaseModel):
    budget_pct: float = Field(100, ge=50, le=150)
    flex_pct: float = Field(30, ge=0, le=100)
    margin: float = Field(DEFAULT_MARGIN, gt=0.15, le=0.9)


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
def retention_plan(size: Annotated[int, Query(ge=100, le=20_000)] = 5000):
    try:
        history = query("SELECT * FROM mi.policy_renewal")
    except psycopg.errors.UndefinedTable:
        history = pd.DataFrame()
    if history.empty:
        raise NotReady("no renewal history yet; run: python -m app.pipeline churn")
    # SYNTHETIC upcoming renewals: a fresh draw whose outcome and contact status are not yet known
    due = generate_renewals(seed=7, n=20_000)[0].drop(columns=["renewed", "contacted"])
    due["policy_id"] = due.policy_id.str.replace("SYN", "DUE")
    return clean({**plan(history, due, size), "products": names("dim_product", "product_id")})


@router.post("/optimize")
def optimize_budget(req: PlanRequest):
    return clean(budget.plan(latest_run(), req.budget_pct, req.flex_pct, req.margin))


class ComparisonRequest(PlanRequest):
    spend: dict[str, Annotated[float, Field(ge=0, le=100_000, allow_inf_nan=False)]]


@router.post("/compare-plan")
def compare_plan(req: ComparisonRequest):
    return clean(budget.compare(latest_run(), req.spend, req.budget_pct, req.flex_pct, req.margin))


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


@router.get("/recommendations")
def recommendations(margin: Margin = DEFAULT_MARGIN):
    run = latest_run()
    plan = budget.plan(run, 100, 30, margin)
    detail = {r["channel_id"]: r for r in roi.channel_detail(Filters(), run, margin)}
    items = []
    for c in sorted(plan["channels"], key=lambda c: -abs(c["recommended_weekly_lakh"] - c["current_weekly_lakh"])):
        if c["action"] == "Hold":
            continue
        unsure = detail[c["channel_id"]]["uncertainty"]
        confidence = "high" if unsure < 0.35 else "medium" if unsure < 0.8 else "low"
        next_step = ("Run a geo holdout test before moving budget." if confidence == "low"
                     else "Phase in over 4-6 weeks and monitor actual against predicted.")
        why = c["reason"]
        verdict = geo_verdict(run["report"]["experiments"], c["channel_id"])
        if verdict == "disagrees":
            confidence = "low"
            why += " A geo holdout test disagrees with the model for this channel."
            next_step = "Repeat the geo holdout test before moving budget."
        elif verdict == "agrees":
            why += " A geo holdout test is consistent with the model for this channel."
        items.append({"title": f"{c['action']} {c['name']} by {abs(c['change']):.0%}",
                      "why": why, "confidence": confidence, "next_step": next_step})
    best = scoring.product_scores(product_rows(Filters(), run, margin))[0]
    items.append({"title": f"Prioritise {best['name']} in campaign planning",
                  "why": f"Top product opportunity score ({best['score']}). {best['reason']}",
                  "confidence": "medium", "next_step": "Validate with real CRM and pricing data."})
    gain = plan["recommended"]["net"] - plan["current"]["net"]
    return clean({"items": items, "yearly_net_gain": gain, "margin": margin,
                  "caveat": "Based on synthetic data. Use to review the method, not to move real budget."})
