"""Region x week modelling panel. Policies and spend are divided by the region's demand
share so one set of channel curves applies to every region."""
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd


@dataclass
class Panel:
    weeks: np.ndarray
    regions: list
    channels: list
    share: np.ndarray      # (R,)
    spend: np.ndarray      # (T, R, C) actual spend, INR lakh
    policies: np.ndarray   # (T, R)
    X: np.ndarray          # (T, R, P) control features
    feature_names: list
    search_inputs: tuple | None = None   # (search interest, [season, tax]) behind search_demand

    @property
    def T(self):
        return len(self.weeks)

    @property
    def y(self):
        return self.policies

    def without_leak(self, stop: int) -> "Panel":
        """The same panel with search_demand derived from the first `stop` weeks only, so that a
        holdout prediction borrows nothing from the weeks it is being tested on."""
        if self.search_inputs is None:
            return self
        X = self.X.copy()
        X[:, :, self.feature_names.index("search_demand")] = _residual(*self.search_inputs, stop=stop) / 10
        return replace(self, X=X)

    def rows(self, stop: int) -> "Panel":
        return replace(self, weeks=self.weeks[:stop], spend=self.spend[:stop],
                       policies=self.policies[:stop], X=self.X[:stop])


def build_panel(marketing, sales, external, shares: dict | None = None,
                channels: list | None = None) -> Panel:
    """`shares` is each region's demand share (population or policy base in real data).
    Defaults to each region's share of policies in the first 26 weeks."""
    weeks = np.sort(sales["week_start"].unique())
    regions = sorted(sales["region_id"].unique())
    channels = channels or sorted(marketing["channel_id"].unique())
    pol = sales.pivot_table(index="week_start", columns="region_id",
                            values="policies_issued", aggfunc="sum").loc[weeks, regions].to_numpy(float)
    if shares is None:
        s = pol[:26].sum(axis=0)
        share = s / s.sum()
    else:
        share = np.array([shares[r] for r in regions])
    sp = marketing.groupby(["week_start", "region_id", "channel_id"])["spend_lakh"].sum()
    full = pd.MultiIndex.from_product([weeks, regions, channels])
    spend = sp.reindex(full, fill_value=0).to_numpy(float).reshape(len(weeks), len(regions), len(channels))

    ext = external.set_index(["week_start", "region_id"])
    T, R = len(weeks), len(regions)
    col = lambda c: ext[c].unstack().loc[weeks, regions].to_numpy(float)
    doy = pd.DatetimeIndex(weeks).day_of_year.to_numpy()
    ang = 2 * np.pi * doy / 365.25
    rep = lambda v: np.repeat(v[:, None], R, axis=1)
    price, search = col("price_index"), col("search_interest")
    tax = col("tax_season")
    season = np.cos(2 * np.pi * (doy - 45) / 365.25)
    feats = {
        "trend": rep(np.arange(T) / 52),
        "season_sin1": rep(np.sin(ang)), "season_cos1": rep(np.cos(ang)),
        "season_sin2": rep(np.sin(2 * ang)), "season_cos2": rep(np.cos(2 * ang)),
        "tax_season": tax, "festival": col("festival"), "fy_end": col("fy_end"),
        "price": (price - 100) / 10,
        "competitor": col("competitor_index") - 1,
        # Demand proxy: search interest net of what season and tax period already explain.
        "search_demand": _residual(search, [rep(season), tax]) / 10,
    }
    for i, r in enumerate(regions):
        d = np.zeros((T, R))
        d[:, i] = 1
        feats[f"region_{r}"] = d
        feats[f"season_{r}"] = d * season[:, None]
    return Panel(weeks=weeks, regions=regions, channels=channels, share=share, spend=spend,
                 policies=pol, X=np.stack(list(feats.values()), axis=2),
                 feature_names=list(feats), search_inputs=(search, [rep(season), tax]))


def _residual(y, regressors, stop: int | None = None):
    """What the regressors do not explain; with `stop`, the fit sees only the first `stop` weeks."""
    A = np.column_stack([np.ones(y.size)] + [r.ravel() for r in regressors])
    seen = y.size if stop is None else stop * y.shape[1]
    coef = np.linalg.lstsq(A[:seen], y.ravel()[:seen], rcond=None)[0]
    return (y.ravel() - A @ coef).reshape(y.shape)
