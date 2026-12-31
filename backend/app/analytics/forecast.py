"""Demand forecast for one product: a regression on trend, season and calendar flags, kept only
if it beats 'same week last year' on the latest half year, which it has not seen."""
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

HOLDOUT = 26
FLAGS = ["tax_season", "fy_end", "festival", "gst_exempt"]


def _features(weeks: pd.DatetimeIndex, flags: pd.DataFrame, start: pd.Timestamp) -> np.ndarray:
    year = weeks.isocalendar().week.to_numpy(float) / 52
    columns = [(weeks - start).days.to_numpy(float) / 364]
    for k in (1, 2, 3):
        columns += [np.sin(2 * np.pi * k * year), np.cos(2 * np.pi * k * year)]
    columns += [flags[f].reindex(weeks).fillna(0).to_numpy(float) for f in flags.columns]
    return np.column_stack(columns)


def _calendar(flags: pd.DataFrame, future: pd.DatetimeIndex) -> pd.DataFrame:
    """Flags for coming weeks, copied from the same week a year or two earlier (an assumption)."""
    rows = {}
    for week in future:
        past = week
        while past not in flags.index and past > flags.index.min():
            past -= pd.Timedelta(weeks=52)
        rows[week] = flags.loc[past] if past in flags.index else 0
    out = pd.DataFrame.from_dict(rows, orient="index", columns=flags.columns)
    if "gst_exempt" in out and len(flags):
        out["gst_exempt"] = flags.gst_exempt.iloc[-1]   # a tax change stays, it does not recur
    return out


def _regression(y: pd.Series, flags: pd.DataFrame, weeks: pd.DatetimeIndex) -> np.ndarray:
    model = Ridge(alpha=0.1).fit(_features(y.index, flags, y.index[0]), np.log1p(y.to_numpy()))
    return np.expm1(model.predict(_features(weeks, flags, y.index[0])))


def forecast(y: pd.Series, flags: pd.DataFrame, ahead: int) -> dict:
    """y: weekly policies indexed by Monday. Returns the next `ahead` weeks and how well each
    method did on the held-out weeks (mean absolute percentage error)."""
    if len(y) < 104:
        raise ValueError("a forecast needs at least two years of weekly sales")
    future = pd.date_range(y.index[-1], periods=ahead + 1, freq="7D")[1:]
    flags = flags.reindex(y.index).fillna(0)
    both = pd.concat([flags, _calendar(flags, future)])
    train, test = y.iloc[:-HOLDOUT], y.iloc[-HOLDOUT:]
    error = lambda pred: float(np.mean(np.abs(pred - test.to_numpy()) / np.maximum(test.to_numpy(), 1)))
    model_error = error(_regression(train, both, test.index))
    naive_error = error(y.shift(52).iloc[-HOLDOUT:].to_numpy())
    if model_error <= naive_error:
        method, values, chosen = "regression", _regression(y, both, future), model_error
    else:
        method, chosen = "same week last year", naive_error
        values = np.array([y.iloc[-52 + i % 52] for i in range(ahead)])
    return {"method": method, "test_error": chosen, "last_year_error": naive_error,
            "values": pd.Series(np.maximum(values, 0), index=future)}


def best_windows(values: pd.Series, weeks: int, count: int = 3) -> list[dict]:
    """The strongest non-overlapping runs of `weeks` weeks, best first."""
    totals = values.rolling(weeks).sum().shift(-(weeks - 1)).dropna()
    taken, out = np.zeros(len(values), bool), []
    for start, total in totals.sort_values(ascending=False, kind="stable").items():
        at = values.index.get_loc(start)
        if not taken[at:at + weeks].any():
            taken[at:at + weeks] = True
            out.append({"start": start.date(), "end": (values.index[at + weeks - 1] + pd.Timedelta(days=6)).date(),
                        "policies": float(total),
                        "against_average": float(total / (values.mean() * weeks) - 1)})
        if len(out) == count:
            break
    return out
