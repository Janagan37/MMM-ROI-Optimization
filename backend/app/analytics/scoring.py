"""Transparent 0-100 scores. Every component is scaled against a fixed, stated anchor so a
score does not change just because another item was added to the comparison."""

CHANNEL_WEIGHTS = {"average_romi": 0.30, "next_rupee_return": 0.35, "certainty": 0.25, "scale": 0.10}
PRODUCT_WEIGHTS = {"demand_growth": 0.35, "unit_contribution": 0.20,
                   "marketing_efficiency": 0.25, "search_interest": 0.20}
ANCHORS = {
    "average_romi": "0 at ROMI -50% or lower, 100 at +150% or higher",
    "next_rupee_return": "0 at marginal ROMI -75%, 100 at +100%",
    "certainty": "100 when the 90% interval is zero wide, 0 when as wide as the estimate x 1.5",
    "scale": "100 when the channel supplies 30% or more of incremental policies",
    "demand_growth": "0 at -20% year on year, 100 at +30%",
    "unit_contribution": "0 at INR 0, 100 at INR 7,000 per policy",
    "marketing_efficiency": "same scale as average ROMI",
    "search_interest": "0 at -10% year-on-year keyword interest, 100 at +25%",
}


def scale(value: float, lo: float, hi: float) -> float:
    return float(min(max((value - lo) / (hi - lo), 0), 1) * 100)


def combine(components: dict, weights: dict) -> float:
    return round(sum(components[k] * w for k, w in weights.items()), 1)


def channel_scores(rows: list[dict]) -> list[dict]:
    total = sum(r["incremental_policies"] for r in rows) or 1
    out = []
    for r in rows:
        c = {
            "average_romi": scale(r["romi"] if r["romi"] is not None else -1, -0.5, 1.5),
            "next_rupee_return": scale(r["marginal_romi"], -0.75, 1.0),
            "certainty": scale(-r["uncertainty"], -1.5, 0),
            "scale": scale(r["incremental_policies"] / total, 0, 0.30),
        }
        out.append({"channel_id": r["channel_id"], "name": r["name"], "components": c,
                    "score": combine(c, CHANNEL_WEIGHTS), "reason": reason(c)})
    return sorted(out, key=lambda x: -x["score"])


def product_scores(rows: list[dict]) -> list[dict]:
    out = []
    for r in rows:
        inputs = {
            "demand_growth": (r["growth"], -0.20, 0.30),
            "unit_contribution": (r["contribution_per_policy"], 0, 7000),
            "marketing_efficiency": (r["romi"], -0.5, 1.5),
            "search_interest": (r["search_growth"], -0.10, 0.25),
        }
        c = {k: None if v is None or v != v else scale(v, lo, hi) for k, (v, lo, hi) in inputs.items()}
        absent = [k.replace("_", " ") for k, v in c.items() if v is None]
        known = {k: v for k, v in c.items() if v is not None}
        why = reason(known) if known else ""
        if absent:
            why = f"{why} No data for: {', '.join(absent)}.".strip()
        out.append({"product_id": r["product_id"], "name": r["name"], "components": c,
                    "score": combine({k: v or 0 for k, v in c.items()}, PRODUCT_WEIGHTS), "reason": why})
    return sorted(out, key=lambda x: -x["score"])


def reason(components: dict) -> str:
    ranked = sorted(components, key=components.get)
    label = lambda k: k.replace("_", " ")
    return (f"Strongest: {label(ranked[-1])} ({components[ranked[-1]]:.0f}/100). "
            f"Weakest: {label(ranked[0])} ({components[ranked[0]]:.0f}/100).")
