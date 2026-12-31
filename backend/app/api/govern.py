"""What people do: decide on recommendations, review facts, plan tests, and read the history."""
from datetime import date
from typing import Literal

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from .. import auth, store
from ..analytics import quality
from ..analytics.data import Filters, fetch, latest_run, names
from ..db import query
from ..model import validate
from ..pipeline import load_panel
from .routes import competitor_facts, recommend
from .util import clean

router = APIRouter(prefix="/api")


class Signed(BaseModel):
    name: str = Field(max_length=60)
    comment: str = Field("", max_length=1000)

    @field_validator("name")
    @classmethod
    def present(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("enter your name")
        return v.strip()


class Decision(Signed):
    key: str = Field(max_length=60)
    action: Literal["approve", "reject", "review", "comment"]


@router.post("/decisions")
def decide(d: Decision, request: Request):
    who, verified = auth.require(request, "analyst" if d.action == "comment" else "approver", d.name)
    run = latest_run()
    item = next((i for i in recommend(run)["items"] if i["key"] == d.key), None)
    if not item:
        raise HTTPException(422, "there is no such recommendation in the current model run")
    # the proposal is copied in, so the record still reads correctly after the model changes
    store.add("decision", d.key, d.action, who, verified, d.comment, run["run_id"], clean({
        k: item.get(k) for k in ("title", "current_weekly_lakh", "proposed_weekly_lakh", "confidence")}))
    return {"saved": True}


class Review(Signed):
    key: str = Field(max_length=40)
    status: Literal["Verified", "Needs review", "Unavailable"]


@router.post("/reviews")
def review(r: Review, request: Request):
    who, verified = auth.require(request, "analyst", r.name)
    fact = next((f for f in competitor_facts() if f["key"] == r.key), None)
    if not fact:
        raise HTTPException(422, "there is no such competitor fact")
    store.add("review", r.key, r.status, who, verified, r.comment,
              detail={"insurer": fact["insurer"], "topic": fact["topic"]})
    return {"saved": True}


def flat(event: dict) -> dict:
    return {**event, **event.pop("detail"), "name": event["actor"]}


@router.get("/decisions")
def decisions():
    return {"decisions": [flat(e) for e in store.events("decision")]}


@router.get("/audit")
def audit(request: Request):
    auth.require(request, "analyst")
    return {"events": [{**e, "action": f"{e['kind']}: {e['action']}"} for e in store.events()]}


@router.get("/whoami")
def whoami(request: Request):
    who = auth.identify(request)
    return {"access_control": auth.configured(), "name": who[0] if who else None,
            "role": who[1] if who else None}


@router.get("/data-quality")
def data_quality():
    every = Filters()
    checks = (quality.marketing_checks(fetch("fact_marketing_weekly", every), pd.Timestamp(date.today()))
              + quality.sales_checks(fetch("fact_sales_weekly", every), set(names("dim_product", "product_id")),
                                     set(names("dim_region", "region_id"))))
    return clean({"checks": checks, "summary": {s: sum(c["status"] == s for c in checks)
                                                for s in ("Passed", "Warning", "Failed")}})


@router.get("/model-performance")
def model_performance():
    run = latest_run()
    panel, _ = load_panel()
    tested = validate.holdout(panel)
    weeks = pd.DatetimeIndex(panel.weeks)
    cut = panel.T - validate.HOLDOUT
    span = lambda w: {"from": w[0], "to": w[-1], "weeks": len(w)}
    region = names("dim_region", "region_id")
    recovery = run["report"]["recovery"]
    versions = query("SELECT run_id, created_at, (report->>'test_mape')::float AS test_mape, "
                     "(report->>'test_r2')::float AS test_r2 FROM mi.model_run ORDER BY run_id DESC")
    versions["created_at"] = versions.created_at.map(lambda d: d.isoformat())
    return clean({
        "run_id": run["run_id"], "validated_at": run["created_at"].isoformat(),
        "periods": {"train": span(weeks[:cut]), "test": span(weeks[cut:])},
        "test_mape": tested["test_mape"], "train_mape": tested["train_mape"],
        "by_region": [{"region": region[r], "test_mape": v} for r, v in tested["test_mape_by_region"].items()],
        "interval_coverage": {"inside": sum(r["ci_low"] <= r["true"] <= r["ci_high"] for r in recovery),
                              "total": len(recovery)},
        "versions": versions.to_dict("records"),
    })


class Plan(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    channel_id: str = Field(max_length=20)
    region_id: str = Field(max_length=20)
    start: date
    weeks: int = Field(ge=2, le=26)
    person: str = Field(min_length=1, max_length=60)


class Result(BaseModel):
    id: int
    measured_weekly_loss: float = Field(allow_inf_nan=False)
    ci_low: float = Field(allow_inf_nan=False)
    ci_high: float = Field(allow_inf_nan=False)
    person: str = Field(min_length=1, max_length=60)


def detectable_loss(region_id: str, weeks: int) -> float:
    """Smallest weekly fall in policies a test this long would usually pick up (80% power), judged
    from how much this region has moved against the others in the last half year."""
    s = fetch("fact_sales_weekly", Filters())
    wide = s.pivot_table(index="week_start", columns="region_id", values="policies_issued", aggfunc="sum")
    share = wide[:26].sum() / wide[:26].sum().sum()
    normal = wide / share
    gap = (normal[region_id] - normal.drop(columns=region_id).mean(axis=1)).tail(26)
    return float(2.8 * np.sqrt(gap.var(ddof=1) * (1 / weeks + 1 / 8)) * share[region_id])


def expected_loss(run: dict, channel_id: str, region_id: str) -> float:
    """What the model says the channel currently brings in that region each week."""
    co = fetch("fact_contribution", Filters(region=region_id, channel=channel_id), run["run_id"])
    recent = co[co.week_start > co.week_start.max() - pd.Timedelta(weeks=52)]
    return float(recent.incremental_policies.sum() / 52)


@router.post("/experiments")
def plan_experiment(p: Plan, request: Request):
    who, verified = auth.require(request, "analyst", p.person.strip())
    if p.channel_id not in names("dim_channel", "channel_id") or p.region_id not in names("dim_region", "region_id"):
        raise HTTPException(422, "unknown channel or region")
    run = latest_run()
    store.add("experiment", p.name, "planned", who, verified, run_id=run["run_id"], detail={
        "name": p.name, "channel_id": p.channel_id, "region_id": p.region_id, "start": p.start.isoformat(),
        "weeks": p.weeks, "detectable_weekly_loss": detectable_loss(p.region_id, p.weeks),
        "model_weekly_loss": expected_loss(run, p.channel_id, p.region_id)})
    return {"saved": True}


def experiment_list() -> list[dict]:
    results = {}
    for e in store.events("experiment-result"):   # newest first
        results.setdefault(e["subject"], e["detail"])
    out = []
    for e in store.events("experiment"):
        r = results.get(str(e["id"]))
        out.append({"id": e["id"], **e["detail"], "person": e["actor"],
                    "status": "Completed" if r else "Planned", **(r or {})})
    return out


@router.get("/experiments")
def experiments():
    return clean({"experiments": experiment_list()})


@router.post("/experiments/result")
def record_result(r: Result, request: Request):
    who, verified = auth.require(request, "analyst", r.person.strip())
    if not r.ci_low <= r.measured_weekly_loss <= r.ci_high:
        raise HTTPException(422, "the measured loss must lie inside its range")
    planned = next((e for e in experiment_list() if e["id"] == r.id), None)
    if not planned:
        raise HTTPException(422, "there is no such experiment")
    expected = planned["model_weekly_loss"]
    verdict = ("Inconclusive" if r.ci_low <= 0 <= r.ci_high else
               "Agrees with the model" if r.ci_low <= expected <= r.ci_high else "Disagrees with the model")
    store.add("experiment-result", str(r.id), "result recorded", who, verified, detail={
        "measured_weekly_loss": r.measured_weekly_loss, "ci_low": r.ci_low, "ci_high": r.ci_high,
        "verdict": verdict})
    return {"saved": True}
