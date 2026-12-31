"""Plan a campaign for one product: its record, when demand is forecast to be high, where, how to
split the money, what competitors publicise, and what to do next. Every piece says what it rests on."""
import numpy as np
import pandas as pd

from . import budget, forecast, roi
from .data import Filters, fetch, names
from .metrics import UNSURE, confidence
from .optimizer import optimize, response

LAKH = 1e5
EXTRA_CAP = 1.0          # a channel is not pushed past double its usual spend: nothing was seen there
UNSURE_CAP = 0.1
CAVEATS = [
    "All sales, spend and customer figures are synthetic. Do not move real budget on them.",
    "The demand forecast is for sales overall; it is not the effect of your campaign.",
    "Channel response was measured across all products, not for this product alone.",
    "Extra policies are steady-state estimates and count every one as this product, a best case.",
    "Contribution is first-year only and uses one assumed margin.",
]


def _weekly(rows: pd.DataFrame) -> pd.Series:
    return rows.groupby("week_start").policies_issued.sum().sort_index().asfreq("7D", fill_value=0).astype(float)


def _money(rupees: float) -> str:
    return f"Rs {rupees / 1e7:.2f} crore" if abs(rupees) >= 1e7 else f"Rs {rupees / LAKH:.1f} lakh"


def _history(pid: str, sales: pd.DataFrame, channel_names: dict) -> dict:
    y = _weekly(sales)
    cut = y.index[-1] - pd.Timedelta(weeks=51)
    now, before = y[y.index >= cut].sum(), y[(y.index < cut) & (y.index >= cut - pd.Timedelta(weeks=52))].sum()
    mk = fetch("fact_marketing_weekly", Filters(product=pid, start=cut.date()))
    by = mk.groupby("channel_id")[["spend_lakh", "attributed_policies"]].sum(min_count=1)
    month = y.groupby(y.index.strftime("%Y-%m")).sum()
    return {"policies_52w": float(now), "policies_previous_52w": float(before),
            "growth": float(now / before - 1) if before else None,
            "premium_52w": float(sales[sales.week_start >= cut].premium.sum()),
            "spend_lakh_52w": float(mk.spend_lakh.sum()),
            "monthly": [{"month": m, "policies": float(v)} for m, v in month.items()],
            "channels": [{"name": channel_names[c], "spend_lakh": float(r.spend_lakh),
                          "attributed_policies": None if pd.isna(r.attributed_policies)
                          or not r.attributed_policies else float(r.attributed_policies)}
                         for c, r in by.sort_values("spend_lakh", ascending=False).iterrows()]}


def _split(run: dict, margin: float, extra: float, weeks: int) -> tuple:
    """Where `extra` lakh a week earns most on top of today's spend, and what it would add."""
    curves, ids, cur, unit, _, _, _, detail = budget._model(run, margin)
    unsure = np.array([detail[c]["uncertainty"] >= UNSURE for c in ids])
    room = cur * np.where(unsure, UNSURE_CAP, EXTRA_CAP)
    if extra > room.sum():
        raise ValueError(f"that is more than the channels can absorb in this time: at most "
                         f"{room.sum() * weeks:.0f} lakh over {weeks} weeks")
    value = [{**c, "beta": c["beta"] * detail[c["channel_id"]]["contribution_per_policy"]} for c in curves]
    alloc = optimize(value, cur.sum() + extra, cur, cur + room)
    gained = lambda cs: float((response(cs, alloc) - response(cs, cur)).sum() * weeks)
    samples = [gained(s) for s in run["curve_samples"]]
    label = names("dim_channel", "channel_id")
    channels = [{"channel_id": c, "name": label[c], "extra_lakh": float((alloc[i] - cur[i]) * weeks),
                 "usual_weekly_lakh": float(cur[i]), "weekly_lakh": float(alloc[i]),
                 "confidence": confidence(detail[c]["uncertainty"])} for i, c in enumerate(ids)]
    channels.sort(key=lambda c: -c["extra_lakh"])
    return channels, gained(curves), float(np.quantile(samples, 0.05)), float(np.quantile(samples, 0.95))


def _suggestions(d: dict) -> list[dict]:
    out = []
    say = lambda basis, text: out.append({"basis": basis, "text": text})
    top = d["timing"]["windows"][0]
    say("model estimate", f"Start around {pd.Timestamp(top['start']):%-d %b %Y}: forecast demand for those {d['weeks']} weeks is "
        f"{top['against_average']:+.0%} against an average stretch. High demand does not by itself show "
        f"that advertising works better then.")
    if not d["region"]:
        big = max(d["regions"], key=lambda r: r["window_policies"])
        fast = max(d["regions"], key=lambda r: r["growth"] or -1)
        say("model estimate", f"Most demand is forecast in {big['region']}; sales grew fastest in "
            f"{fast['region']} ({fast['growth']:+.0%} on the year before).")
    lead = [c for c in d["budget"]["channels"] if c["extra_lakh"] > 0][:3]
    say("model estimate", "Put most of the money into " + ", ".join(
        f"{c['name']} ({c['extra_lakh']:.0f} lakh)" for c in lead) + ".")
    e = d["expected"]
    if e["net"] < 0:
        say("model estimate", f"At this size the campaign does not pay back in its first year: it costs "
            f"{_money(d['budget']['total_lakh'] * LAKH)} and is estimated to return "
            f"{_money(e['contribution'])}. Try a smaller budget, or justify it by renewals.")
    else:
        say("model estimate", f"Estimated first-year contribution is {_money(e['contribution'])} against "
            f"{_money(d['budget']['total_lakh'] * LAKH)} of media.")
    if shaky := [c["name"] for c in lead if c["confidence"] != "high"]:
        say("model estimate", f"{', '.join(shaky)} {'is' if len(shaky) == 1 else 'are'} less well measured: "
            f"confirm with a regional test before spending more there.")
    say("general advice", "Hold one comparable region back from the campaign, so its true effect can be "
        "measured. Plan it on the Experiments page.")
    if d["competitors"]:
        topics = sorted({c["topic"].lower() for c in d["competitors"] if c["topic"]})
        say("general advice", f"Competitors publicise points on {', '.join(topics)}. Compare your product "
            f"with them before claiming anything is unique: this app holds no verified feature list for it.")
    say("general advice", "Have compliance check every claim against IRDAI advertising rules before it runs.")
    return out


def build(run: dict, product_id: str, budget_lakh: float, weeks: int, margin: float,
          region_id: str | None, facts: list[dict], today: pd.Timestamp) -> dict:
    products, regions = names("dim_product", "product_id"), names("dim_region", "region_id")
    if product_id not in products:
        raise ValueError(f"unknown product; choose one of: {', '.join(products.values())}")
    if region_id and region_id not in regions:
        raise ValueError("unknown region")
    sales = fetch("fact_sales_weekly", Filters(product=product_id))
    if sales.empty:
        raise ValueError(f"{products[product_id]} is discontinued or has no recorded sales, so no plan can be made")
    channels, gained, low, high = _split(run, margin, budget_lakh / weeks, weeks)
    here = sales[sales.region_id == region_id] if region_id else sales
    if here.empty:
        raise ValueError("this product has no recorded sales there")
    through = here.week_start.max()
    external = fetch("fact_external_weekly", Filters(region=region_id))
    flags = external.groupby("week_start")[forecast.FLAGS].max()
    stale = max((today - through).days // 7, 0)           # weeks already past but not in the data
    ahead = stale + 52 + weeks
    demand = forecast.forecast(_weekly(here), flags, ahead)
    coming = demand["values"][demand["values"].index >= today]   # a campaign cannot start in a week already under way
    windows = forecast.best_windows(coming, weeks)
    best = pd.date_range(windows[0]["start"], periods=weeks, freq="7D")

    perf = roi.performance(Filters(product=product_id), run, "region_id", margin)
    by_region = []
    for rid, name in regions.items():
        part = sales[sales.region_id == rid]
        if part.empty:
            continue
        y = _weekly(part)
        now, before = y.iloc[-52:].sum(), y.iloc[-104:-52].sum()
        ahead_here = forecast.forecast(y, flags, ahead)["values"]
        by_region.append({"region_id": rid, "region": name, "policies_52w": float(now),
                          "growth": float(now / before - 1) if before else None,
                          "window_policies": float(ahead_here.reindex(best).sum()),
                          "past_romi": float(perf.romi[rid]) if rid in perf.index and pd.notna(perf.romi[rid]) else None})
    by_region.sort(key=lambda r: -r["window_policies"])

    unit = float(roi.unit_economics(Filters(), margin).contribution_per_policy[product_id])
    contribution = gained * unit
    out = {
        "product": {"id": product_id, "name": products[product_id]},
        "region": regions[region_id] if region_id else None,
        "weeks": weeks, "margin": margin, "data_through": through.date().isoformat(),
        "history": _history(product_id, here, names("dim_channel", "channel_id")),
        "timing": {"method": demand["method"], "test_error": demand["test_error"],
                   "last_year_error": demand["last_year_error"],
                   "windows": [{**w, "start": w["start"].isoformat(), "end": w["end"].isoformat()}
                               for w in windows],
                   "weekly": [{"week": w.date().isoformat(), "policies": float(v)}
                              for w, v in coming.iloc[:52].items()]},
        "regions": by_region,
        "budget": {"total_lakh": budget_lakh, "weekly_lakh": budget_lakh / weeks, "channels": channels},
        "expected": {"incremental_policies": gained, "policies_low": low, "policies_high": high,
                     "contribution": contribution, "net": contribution - budget_lakh * LAKH},
        "competitors": [{k: f[k] for k in ("insurer", "product", "topic", "detail", "source_url", "status",
                                           "discovered")} for f in facts if f["status"] != "Unavailable"],
        "caveats": CAVEATS,
    }
    out["suggestions"] = _suggestions(out)
    return out
