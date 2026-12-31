"""Filtered reads from PostgreSQL. Column names are fixed here; values are always bound."""
from dataclasses import dataclass
from datetime import date

import pandas as pd

from ..db import query

COLUMNS = {"region": "region_id", "channel": "channel_id", "product": "product_id",
           "campaign": "campaign_id"}
DIMENSIONS = {
    "fact_marketing_weekly": ("region", "channel", "product", "campaign"),
    "fact_contribution": ("region", "channel", "product", "campaign"),
    "fact_sales_weekly": ("region", "product"),
    "fact_external_weekly": ("region",),
    "fact_decomposition": ("region",),
}


class NotReady(Exception):
    """The database has no trained model yet."""


@dataclass
class Filters:
    start: date | None = None
    end: date | None = None
    region: str | None = None
    channel: str | None = None
    product: str | None = None
    campaign: str | None = None

    def __post_init__(self):
        if self.start and self.end and self.end < self.start:
            raise ValueError("the end date is before the start date")


def fetch(table: str, f: Filters, run_id: int | None = None) -> pd.DataFrame:
    """Rows of mi.<table> matching the filters that apply to that table."""
    where, params = ["true"], {}
    if f.start:
        where.append("week_start >= %(start)s")
        params["start"] = f.start
    if f.end:
        where.append("week_start <= %(end)s")
        params["end"] = f.end
    for name in DIMENSIONS[table]:
        if value := getattr(f, name):
            where.append(f"{COLUMNS[name]} = %({name})s")
            params[name] = value
    if run_id is not None:
        where.append("run_id = %(run_id)s")
        params["run_id"] = run_id
    df = query(f"SELECT * FROM mi.{table} WHERE {' AND '.join(where)}", params)
    if "week_start" in df:
        df["week_start"] = pd.to_datetime(df["week_start"])
    return df


def latest_run() -> dict:
    rows = query("SELECT run_id, created_at, curves, curve_samples, report FROM mi.model_run "
                 "ORDER BY run_id DESC LIMIT 1")
    if rows.empty:
        raise NotReady("no model run yet; run: python -m app.pipeline all")
    return rows.iloc[0].to_dict()


def names(table: str, key: str) -> dict:
    return dict(query(f"SELECT {key}, name FROM mi.{table}").itertuples(index=False, name=None))
