"""Adstock (delayed effect) and saturation (diminishing returns)."""
import numpy as np
from scipy.signal import lfilter


def adstock(x: np.ndarray, decay: float) -> np.ndarray:
    """a[t] = x[t] + decay * a[t-1], along the first axis."""
    return lfilter([1.0], [1.0, -decay], x, axis=0)


def saturate(x: np.ndarray, half_sat: float) -> np.ndarray:
    return 1.0 - np.exp(-x / half_sat)
