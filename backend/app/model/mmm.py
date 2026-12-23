"""Marketing mix model.

    y_rt / w_r = controls_rt . gamma + sum_c beta_c * sat(adstock(spend_rtc / w_r, decay_c), k_c)

Decay and saturation scale are searched by non-linear least squares with weak priors;
for each candidate the linear coefficients are solved with beta_c >= 0.
"""
from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares, lsq_linear

from .panel import Panel
from .transforms import adstock, saturate

# Generic industry-style priors by channel type. These are NOT the synthetic ground truth.
DECAY_PRIOR = {"tv": 0.6, "print": 0.5, "youtube": 0.45, "google": 0.3, "meta": 0.3,
               "affiliate": 0.25, "email": 0.2, "sms": 0.15,
               "radio": 0.3, "outdoor": 0.55, "cinema": 0.35}
DECAY_SD, LOGK_SD, K_MULT = 0.12, 0.4, 1.2


@dataclass
class Model:
    channels: list
    feature_names: list
    decay: np.ndarray
    half_sat: np.ndarray
    beta: np.ndarray
    gamma: np.ndarray

    def curves(self):
        return [{"channel_id": c, "beta": float(b), "decay": float(d), "half_sat": float(k)}
                for c, b, d, k in zip(self.channels, self.beta, self.decay, self.half_sat)]


def _media(panel: Panel, decay, half_sat):
    norm = panel.spend / panel.share[None, :, None]
    return np.stack([saturate(adstock(norm[:, :, i], decay[i]), half_sat[i])
                     for i in range(len(decay))], axis=2)


def fit(panel: Panel, warm: Model | None = None, y: np.ndarray | None = None) -> Model:
    C, P = len(panel.channels), panel.X.shape[2]
    target = ((panel.policies if y is None else y) / panel.share).ravel()
    X = panel.X.reshape(-1, P)
    lower = np.r_[np.full(P, -np.inf), np.zeros(C)]
    norm = panel.spend / panel.share[None, :, None]

    d0 = np.array([DECAY_PRIOR.get(c, 0.3) for c in panel.channels])
    k0 = np.array([K_MULT * max(adstock(norm[:, :, i], d0[i]).mean(), 1e-6) for i in range(C)])
    start = np.r_[d0, np.log(k0)] if warm is None else np.r_[warm.decay, np.log(warm.half_sat)]

    def solve(theta):
        S = _media(panel, theta[:C], np.exp(theta[C:])).reshape(-1, C)
        A = np.hstack([X, S])
        # Cheap unconstrained solve first; fall back to the bounded one if a beta is negative.
        coef = np.linalg.lstsq(A, target, rcond=None)[0]
        if np.any(coef[P:] < 0):
            coef = lsq_linear(A, target, bounds=(lower, np.inf), method="bvls").x
        return coef, target - A @ coef

    sigma = solve(np.r_[d0, np.log(k0)])[1].std()

    def resid(theta):
        _, r = solve(theta)
        prior = np.r_[(theta[:C] - d0) / DECAY_SD, (theta[C:] - np.log(k0)) / LOGK_SD]
        return np.r_[r / sigma, prior]

    bounds = (np.r_[np.zeros(C), np.log(k0) - 2], np.r_[np.full(C, 0.9), np.log(k0) + 2])
    sol = least_squares(resid, np.clip(start, bounds[0] + 1e-6, bounds[1] - 1e-6),
                        bounds=bounds, max_nfev=25 if warm is not None else 100,
                        ftol=1e-7, diff_step=1e-4)
    coef, _ = solve(sol.x)
    return Model(panel.channels, panel.feature_names, sol.x[:C], np.exp(sol.x[C:]),
                 coef[P:], coef[:P])


def predict(model: Model, panel: Panel) -> dict[str, np.ndarray]:
    """All outputs in actual policies: total (T,R), media (T,R,C), controls (T,R,P)."""
    w = panel.share[None, :, None]
    media = _media(panel, model.decay, model.half_sat) * model.beta * w
    controls = panel.X * model.gamma * w
    return {"media": media, "controls": controls, "total": media.sum(axis=2) + controls.sum(axis=2)}
