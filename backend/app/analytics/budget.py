"""Budget scenarios built on the fitted response curves (national, steady weekly spend)."""
import numpy as np

from ..config import DEFAULT_MARGIN
from .data import Filters, fetch, names
from .metrics import UNSURE, cac, confidence, romi
from .optimizer import optimize, response
from .roi import LAKH, channel_detail, current_spend


PROTECTED_FLEX = 0.10   # poorly measured channels move by at most this share
SCENARIOS = [("Conservative", 90, 10), ("Balanced", 100, 20), ("Growth-focused", 115, 30)]


def _bounds(cur, flex, unsure, floor, cap):
    """Lowest and highest weekly spend per channel. The user's own limits always win."""
    f = np.where(unsure, min(flex, PROTECTED_FLEX), flex) if unsure.any() else np.full(len(cur), flex)
    return (np.clip(cur * np.maximum(0, 1 - f), floor, cap),
            np.clip(cur * (1 + f), floor, cap))


def allocation_limits(cur, total, flex, unsure, floor, cap):
    """(lo, hi, flex used). The change limit is widened only as far as the total budget needs."""
    def fits(x):
        lo, hi = _bounds(cur, x, unsure, floor, cap)
        return lo.sum() - 1e-6 <= total <= hi.sum() + 1e-6

    if not fits(flex):
        small, big = flex, max(flex, 0.01)
        while not fits(big) and big < 1e6:
            small, big = big, big * 2
        if not fits(big):
            lo, hi = _bounds(cur, big, unsure, floor, cap)
            raise ValueError(f"the budget of {total:.0f} lakh a week cannot be met within the channel limits "
                             f"({lo.sum():.0f} to {hi.sum():.0f} lakh)")
        for _ in range(60):
            mid = (small + big) / 2
            small, big = (small, mid) if fits(mid) else (mid, big)
        flex = big
    return (*_bounds(cur, flex, unsure, floor, cap), flex)


def _model(run: dict, margin: float, limits: dict | None = None, protect: bool = True):
    """What both the recommendation and a user's plan are judged with, so the two are comparable."""
    curves = run["curves"]
    ids = [c["channel_id"] for c in curves]
    spend_map = current_spend(run)
    cur = np.array([spend_map[c] for c in ids])
    detail = {r["channel_id"]: r for r in channel_detail(Filters(), run, margin)}
    unit_map = {c: detail[c]["contribution_per_policy"] for c in ids}
    unit = np.array([unit_map[c] for c in ids])
    # Optimise contribution, not policy count: scale each curve by its value per policy.
    value = [{**c, "beta": c["beta"] * unit_map[c["channel_id"]]} for c in curves]

    limits = limits or {}
    if unknown := sorted(set(limits) - set(ids)):
        raise ValueError(f"unknown channel: {', '.join(unknown)}")
    pick = lambda key, other: np.array([other if (v := limits.get(c, {}).get(key)) is None else v for c in ids], float)
    floor, cap = pick("min", 0.0), pick("max", np.inf)
    if np.any(floor > cap):
        raise ValueError("a channel minimum is above its maximum")
    unsure = np.array([protect and detail[c]["uncertainty"] >= UNSURE for c in ids])

    def allocate(total, flex_pct):
        lo, hi, used = allocation_limits(cur, total, flex_pct / 100, unsure, floor, cap)
        allocate.used = used * 100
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
                "romi": None if not spend else float(romi(contribution, spend))}

    return curves, ids, cur, unit, allocate, outcome, net_by_sample, detail


def plan(run: dict, budget_pct: float = 100, flex_pct: float = 30,
         margin: float = DEFAULT_MARGIN, limits: dict | None = None, protect: bool = True) -> dict:
    curves, ids, cur, unit, allocate, outcome, _, detail = _model(run, margin, limits, protect)
    total = lambda pct: cur.sum() * pct / 100

    best = allocate(total(budget_pct), flex_pct)
    used_flex = allocate.used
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
            "confidence": confidence(detail[cid]["uncertainty"]),
            "low_confidence": detail[cid]["uncertainty"] >= UNSURE,
            "reason": f"The next rupee here returns {before:+z.0%} at today's spend and {after:+z.0%} "
                      f"at the recommended level."
                      + (" Still below break-even: it gets more only because the total budget is fixed and "
                         "other channels are limited." if verb == "Increase" and after < -0.005 else ""),
        })
    def scenario(name, pct, flex):
        alloc = allocate(total(pct), flex)
        result = outcome(alloc)
        unsure = sum(a for a, c in zip(alloc, ids) if detail[c]["uncertainty"] >= UNSURE)
        return {"name": name, "budget_pct": pct, "flex_pct": allocate.used, **result,
                "incremental_cac": cac(result["spend_lakh"] * LAKH, result["incremental_policies"]),
                "unsure_spend_share": float(unsure / alloc.sum()),
                "channels": [{"channel_id": c, "name": label[c], "current_weekly_lakh": float(cur[i]),
                              "proposed_weekly_lakh": float(alloc[i]),
                              "change": float(alloc[i] / cur[i] - 1) if cur[i] else 0}
                             for i, c in enumerate(ids)]}

    def planning():
        out = []
        for name, pct, flex in SCENARIOS:
            try:
                out.append(scenario(name, pct, flex))
            except ValueError:
                pass   # the user's channel limits rule this total out
        return out

    def sweep():
        out = []
        for p in (70, 80, 90, 100, 110, 120, 130):
            try:
                out.append({"budget_pct": p, **outcome(allocate(total(p), flex_pct))})
            except ValueError:
                pass
        return out

    recommended, current = outcome(best), outcome(cur)
    spend = recommended["spend_lakh"] * LAKH
    sensitivity = []
    for r in (-0.25, -0.1, 0, 0.1, 0.25):
        contribution = recommended["contribution"] * (1 + r)
        sensitivity.append({
            "returns": r, "contribution": contribution, "net": contribution - spend,
            "romi": romi(contribution, spend),
            "gain_over_today": contribution - spend - (current["contribution"] * (1 + r) - current["spend_lakh"] * LAKH)})

    return {
        "margin": margin, "budget_pct": budget_pct, "flex_pct": used_flex,
        "current": current, "recommended": recommended, "channels": channels,
        "scenarios": sweep(), "planning": planning(), "sensitivity": sensitivity,
    }


SMALL = 1e6  # Rs 10 lakh a year: a smaller difference is not worth calling


def compare(run: dict, spend: dict, budget_pct: float = 100, flex_pct: float = 30,
            margin: float = DEFAULT_MARGIN, limits: dict | None = None, protect: bool = True) -> dict:
    """A user's weekly spend per channel (INR lakh; unnamed channels stay at today's) against the
    recommendation. The difference is taken sample by sample, so shared model error cancels out."""
    curves, ids, cur, unit, allocate, outcome, net_by_sample, _ = _model(run, margin, limits, protect)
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
