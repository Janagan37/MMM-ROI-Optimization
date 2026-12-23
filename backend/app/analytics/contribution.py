"""Split modelled channel contribution down to campaign and product, in proportion to each
campaign's adstocked spend in that region and week. This split is an allocation rule, not a
separately estimated effect."""
import numpy as np
import pandas as pd

from ..model.mmm import Model, predict
from ..model.panel import Panel
from ..model.transforms import adstock


def contribution_table(model: Model, panel: Panel, marketing: pd.DataFrame) -> pd.DataFrame:
    media = predict(model, panel)["media"]
    frames = []
    for r, region in enumerate(panel.regions):
        for c, channel in enumerate(panel.channels):
            rows = marketing[(marketing.region_id == region) & (marketing.channel_id == channel)]
            wide = rows.pivot_table(index="week_start", columns="campaign_id",
                                    values="spend_lakh", aggfunc="sum")
            wide = wide.reindex(panel.weeks, fill_value=0).fillna(0)
            stock = adstock(wide.to_numpy(float), model.decay[c])
            total = stock.sum(axis=1, keepdims=True)
            alloc = stock / np.where(total > 0, total, 1) * media[:, r, c][:, None]
            long = pd.DataFrame(alloc, index=wide.index, columns=wide.columns).stack().reset_index()
            long.columns = ["week_start", "campaign_id", "incremental_policies"]
            long = long[long.incremental_policies > 0.01]
            long["region_id"], long["channel_id"] = region, channel
            frames.append(long)
    out = pd.concat(frames, ignore_index=True)
    products = marketing.drop_duplicates("campaign_id").set_index("campaign_id")["product_id"]
    out["product_id"] = out["campaign_id"].map(products)
    return out


def decomposition_table(model: Model, panel: Panel) -> pd.DataFrame:
    """Weekly policies per component. Components plus 'unexplained' add up to actual sales."""
    pred = predict(model, panel)
    groups = {
        "baseline demand": lambda n: n.startswith("region_") or n == "trend",
        "seasonality": lambda n: n.startswith("season_"),
        "tax season": lambda n: n in ("tax_season", "fy_end"),
        "festivals": lambda n: n == "festival",
        "price and GST": lambda n: n == "price",
        "competitors": lambda n: n == "competitor",
        "search demand": lambda n: n == "search_demand",
    }
    parts = {name: pred["controls"][:, :, [i for i, f in enumerate(panel.feature_names) if match(f)]].sum(2)
             for name, match in groups.items()}
    parts["marketing"] = pred["media"].sum(2)
    parts["unexplained"] = panel.policies - pred["total"]
    index = pd.MultiIndex.from_product([panel.weeks, panel.regions], names=["week_start", "region_id"])
    return pd.concat([pd.DataFrame({"component": k, "policies": v.ravel()}, index=index).reset_index()
                      for k, v in parts.items()], ignore_index=True)
