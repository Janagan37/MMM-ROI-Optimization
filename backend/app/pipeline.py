"""generate -> clean -> load -> train -> churn.  Run:  python -m app.pipeline all"""
import json
import sys

import pandas as pd
from psycopg.types.json import Jsonb

from .config import BACKEND, DATA_DIR
from .db import connect, copy_frame, query
from .etl.clean import clean_marketing, dirty_marketing
from .model import validate
from .model.churn import analyse
from .model.mmm import fit
from .model.panel import build_panel
from .analytics.contribution import contribution_table, decomposition_table
from .synth import ground_truth as gt
from .synth.catalog import DISCONTINUED, PRODUCTS
from .synth.generate import generate
from .synth.renewals import generate_renewals
from .synth.social import keyword_interest, social_posts

RAW = DATA_DIR / "synthetic" / "raw"
SYN = DATA_DIR / "synthetic"


def make_data(seed: int = 42) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    data = generate(seed)
    weeks = pd.DatetimeIndex(data["external"].week_start.unique())
    dirty_marketing(data["marketing"], seed).to_csv(RAW / "marketing_weekly_SYNTHETIC.csv", index=False)
    data["sales"].to_csv(SYN / "sales_weekly_SYNTHETIC.csv", index=False)
    data["external"].to_csv(SYN / "external_weekly_SYNTHETIC.csv", index=False)
    data["truth"].to_csv(SYN / "ground_truth_SYNTHETIC.csv", index=False)
    social_posts(weeks, seed).to_csv(SYN / "social_posts_SYNTHETIC.csv", index=False)
    keyword_interest(weeks, seed).to_csv(SYN / "keyword_interest_SYNTHETIC.csv", index=False)
    print(f"synthetic data written to {SYN}")


def load() -> None:
    read = lambda name, **kw: pd.read_csv(SYN / name, parse_dates=kw.pop("dates", ["week_start"]))
    marketing, report = clean_marketing(pd.read_csv(RAW / "marketing_weekly_SYNTHETIC.csv"))
    print("cleaning:", json.dumps(report))
    marketing.to_csv(SYN / "marketing_weekly_SYNTHETIC.csv", index=False)
    for col in ("impressions", "clicks", "reach"):
        marketing[col] = marketing[col].astype("Int64")
    campaigns = marketing.drop_duplicates("campaign_id")[["campaign_id", "channel_id", "product_id"]].copy()
    campaigns["quarter"] = campaigns.campaign_id.str.rsplit("-", n=1).str[1]
    products = pd.DataFrame(PRODUCTS + DISCONTINUED)
    products = products.rename(columns={"id": "product_id"})[["product_id", "name", "segment", "status", "note"]]

    with connect() as conn, conn.cursor() as cur:
        cur.execute((BACKEND / "sql" / "schema.sql").read_text())
        copy_frame(cur, "mi.dim_region", pd.DataFrame(gt.REGIONS)[["id", "name"]].rename(columns={"id": "region_id"}))
        copy_frame(cur, "mi.dim_channel", pd.DataFrame(gt.CHANNELS)[["id", "name"]].rename(columns={"id": "channel_id"}))
        copy_frame(cur, "mi.dim_product", products)
        copy_frame(cur, "mi.dim_campaign", campaigns)
        copy_frame(cur, "mi.fact_marketing_weekly", marketing)
        copy_frame(cur, "mi.fact_sales_weekly", read("sales_weekly_SYNTHETIC.csv"))
        copy_frame(cur, "mi.fact_external_weekly", read("external_weekly_SYNTHETIC.csv"))
        copy_frame(cur, "mi.social_post", read("social_posts_SYNTHETIC.csv", dates=["posted"]))
        copy_frame(cur, "mi.keyword_interest", read("keyword_interest_SYNTHETIC.csv"))
        copy_frame(cur, "mi.competitor_fact",
                   pd.read_csv(DATA_DIR.parent / "backend" / "data" / "reference" / "competitor_facts.csv"))
        copy_frame(cur, "synthetic_truth.channel_effect", read("ground_truth_SYNTHETIC.csv"))
    print("database loaded")


def load_panel():
    """(panel, marketing rows) from the database, as the model is trained on them."""
    marketing = query("SELECT week_start, region_id, channel_id, campaign_id, product_id, spend_lakh "
                      "FROM mi.fact_marketing_weekly")
    sales = query("SELECT week_start, region_id, product_id, policies_issued FROM mi.fact_sales_weekly")
    external = query("SELECT * FROM mi.fact_external_weekly")
    for df in (marketing, sales, external):
        df["week_start"] = pd.to_datetime(df["week_start"])
    return build_panel(marketing, sales, external), marketing


def train(reps: int = 80) -> None:
    panel, marketing = load_panel()
    model = fit(panel)
    print("fitted; validating...")
    report = validate.holdout(panel)
    report["stability"] = validate.stability(panel)
    report["experiments"] = validate.experiments(panel, model)
    samples = validate.bootstrap(panel, model, reps)
    truth = query("SELECT channel_id, sum(incremental_policies) AS v FROM synthetic_truth.channel_effect "
                  "GROUP BY 1").set_index("channel_id").v.reindex(panel.channels)
    from .model.mmm import predict
    est = predict(model, panel)["media"].sum(axis=(0, 1))
    boot = pd.DataFrame([predict(s, panel)["media"].sum(axis=(0, 1)) for s in samples], columns=panel.channels)
    report["recovery"] = [
        {"channel_id": c, "estimated": float(e), "true": float(truth[c]), "error": float(e / truth[c] - 1),
         "ci_low": float(boot[c].quantile(0.05)), "ci_high": float(boot[c].quantile(0.95))}
        for c, e in zip(panel.channels, est)]
    report["price_effect_per_10_index_points"] = float(model.gamma[panel.feature_names.index("price")])

    contrib = contribution_table(model, panel, marketing)
    decomp = decomposition_table(model, panel)
    with connect() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO mi.model_run (curves, curve_samples, report) VALUES (%s,%s,%s) RETURNING run_id",
                    (Jsonb(model.curves()), Jsonb([s.curves() for s in samples]), Jsonb(report)))
        run_id = cur.fetchone()[0]
        copy_frame(cur, "mi.fact_contribution", contrib.assign(run_id=run_id))
        copy_frame(cur, "mi.fact_decomposition", decomp.assign(run_id=run_id))
    print(f"model run {run_id}: test MAPE {report['test_mape']:.1%}")


def churn(seed: int = 42) -> None:
    policies, truth = generate_renewals(seed)
    report = analyse(policies, truth)
    with connect() as conn, conn.cursor() as cur:
        cur.execute((BACKEND / "sql" / "churn.sql").read_text())
        copy_frame(cur, "mi.policy_renewal", policies)
        cur.execute("INSERT INTO mi.churn_report (report) VALUES (%s)", (Jsonb(report),))
    print(f"churn: {report['left_share']:.1%} left, test AUC {report['test_auc']:.2f}")


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    steps = {"generate": [make_data], "load": [load], "train": [train], "churn": [churn],
             "all": [make_data, load, train, churn]}
    if step not in steps:
        sys.exit(f"usage: python -m app.pipeline [{'|'.join(steps)}]")
    for f in steps[step]:
        f()
