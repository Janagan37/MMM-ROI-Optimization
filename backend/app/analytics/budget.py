"""Budget scenarios built on the fitted response curves (national, steady weekly spend)."""
import numpy as np

from ..config import DEFAULT_MARGIN
from .data import Filters, fetch, names
from .optimizer import optimize, response
from .roi import LAKH, channel_detail, current_spend


def _model(run: dict, margin: float):
    """What both the recommendation and a user's plan are judged with, so the two are comparable."""
    curves = run["curves"]
    ids = [c["channel_id"] for c in curves]
    spend_map = current_spend(run)
    cur = np.array([spend_map[c] for c in ids])
    unit_map = {r["channel_id"]: r["contribution_per_policy"]
                for r in channel_detail(Filters(), run, margin)}
    unit = np.array([unit_map[c] for c in ids])
    # Optimise contribution, not policy count: scale each curve by its value per policy.
    value = [{**c, "beta": c["beta"] * unit_map[c["channel_id"]]} for c in curves]

    def allocate(total, flex_pct):
        pct = 100 * total / cur.sum()
        flex = max(flex_pct, abs(pct - 100))
        lo, hi = cur * max(0, 1 - flex / 100), cur * (1 + flex / 100)
        return optimize(value, total, lo, hi)

    def net_by_sample(alloc):
        return np.array([52 * ((response(s, alloc) * unit).sum() - alloc.sum() * LAKH)
                         for s in run["curve_samples"]])

    def outcome(alloc):
        weekly = response(curves, alloc)
        samples = [52 * response(s, alloc).sum() for s in run["curve_samples"]]
        policies = 52 * weekly.sum()
        contribution = 52 * (weekly * unit).sum()
        spend = 52 * alloc.sum() * LAKH
        return {"spend_lakh": float(52 * alloc.sum()), "incremental_policies": float(policies),
                "policies_low": float(np.quantile(samples, 0.05)),
                "policies_high": float(np.quantile(samples, 0.95)),
                "contribution": float(contribution), "net": float(contribution - spend),
                "romi": float(contribution / spend - 1) if spend else None}

    return curves, ids, cur, unit, allocate, outcome, net_by_sample


def plan(run: dict, budget_pct: float = 100, flex_pct: float = 30,
         margin: float = DEFAULT_MARGIN) -> dict:
    curves, ids, cur, unit, allocate, outcome, _ = _model(run, margin)
    total = lambda pct: cur.sum() * pct / 100

    best = allocate(total(budget_pct), flex_pct)
    label = names("dim_channel", "channel_id")

    def marginal(i, s):
        step = max(s * 0.01, 0.01)
        gain = response([curves[i]], [s + step])[0] - response([curves[i]], [s])[0]
        return float(gain * unit[i] / (step * LAKH) - 1)

    channels = []
    for i, cid in enumerate(ids):
        change = best[i] / cur[i] - 1 if cur[i] else 0
        before, after = marginal(i, cur[i]), marginal(i, best[i])
        verb = "Increase" if change > 0.02 else "Reduce" if change < -0.02 else "Hold"
        channels.append({
            "channel_id": cid, "name": label[cid], "current_weekly_lakh": float(cur[i]),
            "recommended_weekly_lakh": float(best[i]), "change": float(change), "action": verb,
            "marginal_romi_now": before, "marginal_romi_after": after,
            "reason": f"The next rupee here returns {before:+.0%} at today's spend and {after:+.0%} "
                      f"at the recommended level, relative to other channels.",
        })
    return {
        "margin": margin, "budget_pct": budget_pct, "flex_pct": max(flex_pct, abs(budget_pct - 100)),
        "current": outcome(cur), "recommended": outcome(best), "channels": channels,
        "scenarios": [{"budget_pct": p, **outcome(allocate(total(p), flex_pct))}
                      for p in (70, 80, 90, 100, 110, 120, 130)],
    }


SMALL = 1e6  # Rs 10 lakh a year: a smaller difference is not worth calling


def compare(run: dict, spend: dict, budget_pct: float = 100, flex_pct: float = 30,
            margin: float = DEFAULT_MARGIN) -> dict:
    """A user's weekly spend per channel (INR lakh; unnamed channels stay at today's) against the
    recommendation. The difference is taken sample by sample, so shared model error cancels out."""
    curves, ids, cur, unit, allocate, outcome, net_by_sample = _model(run, margin)
    unknown = sorted(set(spend) - set(ids))
    if unknown:
        raise ValueError(f"unknown channel: {', '.join(unknown)}")
    yours = np.array([spend.get(c, cur[i]) for i, c in enumerate(ids)], float)
    best = allocate(cur.sum() * budget_pct / 100, flex_pct)

    seen = fetch("fact_marketing_weekly", Filters()).groupby(["week_start", "channel_id"]).spend_lakh.sum()
    seen = seen.groupby("channel_id").agg(["min", "max"])
    outside = [c for i, c in enumerate(ids)
               if spend.get(c) is not None and not seen["min"][c] - 0.05 <= yours[i] <= seen["max"][c] + 0.05]

    out = {"current": outcome(cur), "recommended": outcome(best), "yours": outcome(yours)}
    difference = out["yours"]["net"] - out["recommended"]["net"]
    low, high = np.quantile(net_by_sample(yours) - net_by_sample(best), [0.05, 0.95])
    low, high = min(float(low), difference), max(float(high), difference)
    if outside:
        verdict = "not enough evidence"
    elif abs(difference) < SMALL or low < 0 < high:
        verdict = "too close to call"
    else:
        verdict = "better" if difference > 0 else "worse"

    label = names("dim_channel", "channel_id")
    gap = 52 * ((response(curves, yours) - response(curves, best)) * unit - (yours - best) * LAKH)
    same_total = abs(yours.sum() - best.sum()) <= 0.001 * best.sum()
    return {
        **out,
        "best_for_your_budget": None if same_total else outcome(allocate(yours.sum(), flex_pct)),
        "net_difference": difference, "net_difference_low": low, "net_difference_high": high,
        "verdict": verdict, "outside_history": outside,
        "biggest_gap": label[ids[int(np.argmax(np.abs(gap)))]],
        "channels": [{"channel_id": c, "name": label[c], "current_weekly_lakh": float(cur[i]),
                      "recommended_weekly_lakh": float(best[i]), "your_weekly_lakh": float(yours[i]),
                      "seen_min": float(seen["min"][c]), "seen_max": float(seen["max"][c]),
                      "outside": c in outside} for i, c in enumerate(ids)],
    }
