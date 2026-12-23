"""Budget scenarios built on the fitted response curves (national, steady weekly spend)."""
import numpy as np

from ..config import DEFAULT_MARGIN
from .data import Filters, names
from .optimizer import optimize, response
from .roi import LAKH, channel_detail, current_spend


def plan(run: dict, budget_pct: float = 100, flex_pct: float = 30,
         margin: float = DEFAULT_MARGIN) -> dict:
    curves = run["curves"]
    ids = [c["channel_id"] for c in curves]
    spend_map = current_spend(run)
    cur = np.array([spend_map[c] for c in ids])
    unit_map = {r["channel_id"]: r["contribution_per_policy"]
                for r in channel_detail(Filters(), run, margin)}
    unit = np.array([unit_map[c] for c in ids])
    # Optimise contribution, not policy count: scale each curve by its value per policy.
    value = [{**c, "beta": c["beta"] * unit_map[c["channel_id"]]} for c in curves]

    def allocate(pct, flex):
        flex = max(flex, abs(pct - 100))
        lo, hi = cur * max(0, 1 - flex / 100), cur * (1 + flex / 100)
        return optimize(value, cur.sum() * pct / 100, lo, hi)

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

    best = allocate(budget_pct, flex_pct)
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
        "scenarios": [{"budget_pct": p, **outcome(allocate(p, flex_pct))}
                      for p in (70, 80, 90, 100, 110, 120, 130)],
    }
