"""Out-of-sample accuracy, stability, uncertainty, benchmarks and experiment read-outs."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from ..synth.ground_truth import EXPERIMENTS
from .mmm import Model, fit, predict
from .panel import Panel

HOLDOUT = 26


def mape(y, pred) -> float:
    return float(np.mean(np.abs(pred - y) / y))


def holdout(panel: Panel) -> dict:
    panel = panel.without_leak(panel.T - HOLDOUT)
    train = fit(panel.rows(panel.T - HOLDOUT))
    pred = predict(train, panel)["total"]
    test = slice(panel.T - HOLDOUT, panel.T)
    y = panel.policies
    national_y, national_p = y.sum(1), pred.sum(1)
    ss = lambda a, b: 1 - np.sum((a - b) ** 2) / np.sum((a - a.mean()) ** 2)

    # Predictive benchmarks only: they say nothing about incrementality.
    lag = lambda k: np.vstack([np.repeat(panel.spend[:1], k, 0), panel.spend[:-k]])
    features = np.concatenate([panel.X, panel.spend, lag(1), lag(2)], axis=2)
    features = features.reshape(panel.T * len(panel.regions), -1)
    target = (y / panel.share).ravel()
    cut = (panel.T - HOLDOUT) * len(panel.regions)
    gbm = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, random_state=0)
    gbm.fit(features[:cut], target[:cut])
    gbm_pred = gbm.predict(features).reshape(y.shape) * panel.share
    last_year = y[panel.T - HOLDOUT - 52: panel.T - 52]

    return {
        "holdout_weeks": HOLDOUT,
        "test_mape_by_region": {r: mape(y[test, i], pred[test, i]) for i, r in enumerate(panel.regions)},
        "train_mape": mape(national_y[:-HOLDOUT], national_p[:-HOLDOUT]),
        "test_mape": mape(national_y[test], national_p[test]),
        "test_r2": float(ss(national_y[test], national_p[test])),
        "test_mape_gradient_boosting": mape(national_y[test], gbm_pred.sum(1)[test]),
        "test_mape_same_week_last_year": mape(national_y[test], last_year.sum(1)),
        "actual_vs_predicted": [
            {"week": str(pd.Timestamp(w).date()), "actual": float(a), "predicted": float(p),
             "holdout": i >= panel.T - HOLDOUT}
            for i, (w, a, p) in enumerate(zip(panel.weeks, national_y, national_p))],
    }


def stability(panel: Panel) -> list[dict]:
    """Refit on expanding windows; a stable channel effect should not jump around."""
    out = []
    for stop in (104, 117, 130, 143, panel.T):
        sub = panel.rows(stop)
        media = predict(fit(sub), sub)["media"].sum(axis=(0, 1)) / stop
        out += [{"weeks_used": stop, "channel_id": c, "weekly_incremental": float(v)}
                for c, v in zip(panel.channels, media)]
    return out


def bootstrap(panel: Panel, model: Model, reps: int = 80, block: int = 8, seed: int = 0) -> list[Model]:
    """Moving-block residual bootstrap over weeks."""
    rng = np.random.default_rng(seed)
    fitted = predict(model, panel)["total"]
    resid = (panel.policies - fitted) / panel.share
    samples = []
    for _ in range(reps):
        starts = rng.integers(0, panel.T - block + 1, panel.T // block + 1)
        idx = np.concatenate([np.arange(s, s + block) for s in starts])[:panel.T]
        y = fitted + resid[idx] * panel.share
        samples.append(fit(panel, warm=model, y=y))
    return samples


def experiments(panel: Panel, model: Model) -> list[dict]:
    """Geo holdout read-out: difference-in-differences on demand-share-adjusted policies,
    compared with what the model says the switched-off channel should have been worth."""
    norm = panel.policies / panel.share
    weeks = pd.DatetimeIndex(panel.weeks)
    media = predict(model, panel)["media"]
    out = []
    for e in EXPERIMENTS:
        if e["channel"] not in panel.channels:
            continue
        r = panel.regions.index(e["region"])
        c = panel.channels.index(e["channel"])
        start = weeks.get_indexer([pd.Timestamp(e["start"])])[0]
        if start < 8 or start + e["weeks"] > panel.T:
            continue
        pre, during = slice(start - 8, start), slice(start, start + e["weeks"])
        gap = norm[:, r] - np.delete(norm, r, axis=1).mean(axis=1)
        lost = -(gap[during].mean() - gap[pre].mean()) * panel.share[r]
        se = np.sqrt(gap[during].var(ddof=1) / e["weeks"] + gap[pre].var(ddof=1) / 8) * panel.share[r]
        model_lost = media[pre, r, c].mean() - media[during, r, c].mean()
        out.append({"id": e["id"], "channel_id": e["channel"], "region_id": e["region"],
                    "start": e["start"], "weeks": e["weeks"],
                    "measured_weekly_loss": float(lost), "ci_low": float(lost - 1.96 * se),
                    "ci_high": float(lost + 1.96 * se), "model_weekly_loss": float(model_lost)})
    return out
