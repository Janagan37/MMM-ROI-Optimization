"""Budget allocation over concave response curves (weekly national spend, INR lakh)."""
import numpy as np


def response(curves: list[dict], spend: np.ndarray) -> np.ndarray:
    """Weekly incremental policies per channel at a steady weekly spend."""
    return np.array([c["beta"] * -np.expm1(-s / (1 - c["decay"]) / c["half_sat"])
                     for c, s in zip(curves, spend)])


def optimize(curves, budget: float, lo, hi, steps: int = 4000) -> np.ndarray:
    """Greedy marginal allocation. Optimal because each curve is concave."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    if not lo.sum() - 1e-6 <= budget <= hi.sum() + 1e-6:
        raise ValueError(f"budget {budget:.1f} is outside the channel limits "
                         f"{lo.sum():.1f} to {hi.sum():.1f}")
    alloc = lo.copy()
    remaining = budget - lo.sum()
    step = max(remaining / steps, 1e-9)
    while remaining > 1e-9:
        add = np.minimum(np.minimum(step, hi - alloc), remaining)
        gain = response(curves, alloc + add) - response(curves, alloc)
        gain = np.where(add > 1e-12, gain / np.maximum(add, 1e-12), -np.inf)
        best = int(np.argmax(gain))
        if not np.isfinite(gain[best]):
            break
        alloc[best] += add[best]
        remaining -= add[best]
    return alloc
