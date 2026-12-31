"""Compares a period with the one before it and says, in words, what moved. Every sentence is built
from the same figures the pages show."""
from dataclasses import replace

import pandas as pd

from . import quality
from .data import Filters, fetch, names
from .metrics import UNSURE
from .roi import channel_detail, performance, totals

YEAR = 52


def windows(weeks, start, end):
    """((from, to), (from, to), basis) for the selection and the equal stretch before it, or None."""
    weeks = pd.DatetimeIndex(weeks).sort_values()
    keep = weeks[(weeks >= pd.Timestamp(start or weeks[0])) & (weeks <= pd.Timestamp(end or weeks[-1]))]
    if keep.empty:
        return None
    n, i = len(keep), weeks.get_loc(keep[0])
    if i >= n:
        return (keep[0], keep[-1]), (weeks[i - n], weeks[i - 1]), "selection"
    if n >= 2 * YEAR:
        return (keep[-YEAR], keep[-1]), (keep[-2 * YEAR], keep[-YEAR - 1]), "last 52 weeks"
    return None


def indian(value: float) -> str:
    """1234567 -> 12,34,567."""
    digits = str(abs(round(value)))
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return ",".join(groups + [tail])


def _percent(v: float) -> str:
    return f"{v:+z.0%}"


def _note(text, evidence, kind="change"):
    return {"text": text, "evidence": evidence, "kind": kind}


def _extremes(change: pd.Series):
    """The largest rise and the largest fall, leaving out either if there is none."""
    change = change.dropna()
    if change.empty:
        return []
    picks = []
    if change.max() > 0:
        picks.append(change.idxmax())
    if change.min() < 0:
        picks.append(change.idxmin())
    return picks


def compare(f: Filters, run: dict, margin: float):
    """(comparison or None, list of insights)."""
    weeks = fetch("fact_sales_weekly", Filters()).week_start.unique()
    found = windows(weeks, f.start, f.end)
    if fetch("fact_sales_weekly", f).empty:
        return None, []
    notes = warnings(f, run, margin)
    if not found:
        return None, notes
    now, before, basis = found
    f_now, f_before = (replace(f, start=a.date(), end=b.date()) for a, b in (now, before))
    cur, old = totals(f_now, run, margin), totals(f_before, run, margin)
    change = {k: cur[k] / old[k] - 1 if cur[k] is not None and old[k] else None
              for k in cur if k != "romi"}
    change["romi"] = None if cur["romi"] is None or old["romi"] is None else cur["romi"] - old["romi"]
    period = lambda w: {"from": w[0].date().isoformat(), "to": w[1].date().isoformat()}
    comparison = {"basis": basis, "period": period(now), "earlier": period(before),
                  "current": cur, "previous": old, "change": change}
    return comparison, changes(f_now, f_before, run, margin) + notes


def changes(now: Filters, before: Filters, run: dict, margin: float) -> list[dict]:
    notes = []
    channel = names("dim_channel", "channel_id")
    a, b = (performance(x, run, "channel_id", margin) for x in (now, before))
    moved = a.incremental_policies - b.incremental_policies
    for cid in _extremes(moved):
        direction = "more" if moved[cid] > 0 else "fewer"
        notes.append(_note(f"{channel[cid]} added {indian(moved[cid])} {direction} incremental policies than "
                           f"in the earlier period.", "model estimate"))
    fall = (a.romi - b.romi).dropna()
    if not fall.empty and fall.min() < -0.05:
        cid = fall.idxmin()
        notes.append(_note(f"{channel[cid]}: average return on spend fell from {_percent(b.romi[cid])} to "
                           f"{_percent(a.romi[cid])}.", "model estimate"))

    product = names("dim_product", "product_id")
    sold = lambda x: fetch("fact_sales_weekly", x).groupby("product_id").policies_issued.sum()
    growth = (sold(now) / sold(before) - 1).dropna()
    for pid in _extremes(growth):
        notes.append(_note(f"{product[pid]} sales {'rose' if growth[pid] > 0 else 'fell'} "
                           f"{abs(growth[pid]):.0%}.", "recorded"))

    def weekly(x):
        d = fetch("fact_decomposition", x, run["run_id"])
        return d.groupby("component").policies.sum() / max(d.week_start.nunique(), 1)

    outside = (weekly(now) - weekly(before)).drop(["baseline demand", "marketing", "unexplained"],
                                                  errors="ignore").dropna()
    if not outside.empty and outside.abs().max() >= 1:
        name = outside.abs().idxmax()
        notes.append(_note(f"Outside marketing, {name} moved demand the most: "
                           f"{indian(outside[name])} {'more' if outside[name] > 0 else 'fewer'} policies "
                           f"a week than before.", "model estimate"))
    return notes


def warnings(f: Filters, run: dict, margin: float) -> list[dict]:
    """Reasons not to trust a number too far."""
    rows = channel_detail(f, run, margin)
    spend = sum(r["spend_lakh"] for r in rows)
    weak = [r for r in rows if r["uncertainty"] >= UNSURE]
    notes = []
    if weak and spend:
        notes.append(_note(
            f"Poorly measured: {', '.join(r['name'] for r in weak)} "
            f"({sum(r['spend_lakh'] for r in weak) / spend:.0%} of spend). Do not move their budgets on the "
            f"model alone.", "model estimate", "warning"))
    checks = quality.marketing_checks(fetch("fact_marketing_weekly", Filters()), pd.Timestamp.today())
    flagged = [c["check"].lower() for c in checks if c["status"] != "Passed"]
    if flagged:
        notes.append(_note(f"Data to look at: {', '.join(flagged)}. See Data quality.", "recorded", "warning"))
    shown = {r["channel_id"]: r["name"] for r in rows}
    for e in run["report"]["experiments"]:
        if e["channel_id"] in shown and not e["ci_low"] <= e["model_weekly_loss"] <= e["ci_high"]:
            notes.append(_note(f"A regional holdout test of {shown[e['channel_id']]} disagrees with the model.",
                               "recorded", "warning"))
    return notes
