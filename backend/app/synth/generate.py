"""Generate the SYNTHETIC weekly dataset from the ground truth. Deterministic per seed."""
import numpy as np
import pandas as pd

from ..model.transforms import adstock, saturate
from . import ground_truth as gt
from .catalog import AFFINITY, PRODUCTS

N_WEEKS = 156
START = "2023-12-25"  # Monday; ends 2026-12-14
DIWALI = ["2023-11-12", "2024-11-01", "2025-10-21", "2026-11-08"]  # approximate
CPM = {"google": 180, "meta": 120, "youtube": 150, "tv": 250, "print": 300, "affiliate": 200, "email": 40, "sms": 150,
       "radio": 90, "outdoor": 110, "cinema": 450}
CTR = {"google": 0.035, "meta": 0.012, "youtube": 0.006, "affiliate": 0.02, "email": 0.025, "sms": 0.015}
LEADS_PER_LAKH = {"google": 75, "meta": 90, "youtube": 20, "tv": 12, "print": 9, "affiliate": 85, "email": 140, "sms": 60,
                  "radio": 14, "outdoor": 8, "cinema": 6}
# Platform "attributed" policies over-credit click channels on purpose.
ATTRIB_PER_LAKH = {"google": 75, "meta": 48, "youtube": 9, "tv": 0, "print": 0, "affiliate": 80, "email": 90, "sms": 30,
                  "radio": 0, "outdoor": 0, "cinema": 0}


def _ar(rng, n, rho, sd):
    x = np.zeros(n)
    for t in range(1, n):
        x[t] = rho * x[t - 1] + rng.normal(0, sd)
    return x


def calendar(weeks: pd.DatetimeIndex) -> pd.DataFrame:
    mid = weeks + pd.Timedelta(days=3)
    fest = np.zeros(len(weeks), int)
    for d in pd.to_datetime(DIWALI):
        fest |= ((mid >= d - pd.Timedelta(days=21)) & (mid <= d + pd.Timedelta(days=10))).astype(int)
    return pd.DataFrame({
        "week_start": weeks,
        "tax_season": (mid.month <= 3).astype(int),
        "fy_end": ((mid.month == 3) & (mid.day >= 8)).astype(int),
        "festival": fest,
        "gst_exempt": (weeks >= pd.Timestamp(gt.GST_EFFECTIVE)).astype(int),
    })


def price_index(weeks: pd.DatetimeIndex) -> np.ndarray:
    """Customer-paid price index (100 = first week), including GST."""
    base = np.ones(len(weeks))
    for date, pct in gt.PRICE_REVISIONS:
        base[weeks >= pd.Timestamp(date)] *= 1 + pct
    exempt = weeks >= pd.Timestamp(gt.GST_EFFECTIVE)
    tax = np.where(exempt, 1 + gt.GST_ITC_PASS_THROUGH, 1 + gt.GST_OLD_RATE)
    return 100 * base * tax / (1 + gt.GST_OLD_RATE)


def generate(seed: int = 42) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    weeks = pd.date_range(START, periods=N_WEEKS, freq="7D")
    cal = calendar(weeks)
    T = N_WEEKS
    t = np.arange(T)
    ang = 2 * np.pi * (weeks.day_of_year.to_numpy() - 45) / 365.25
    price = price_index(weeks)
    latent = _ar(rng, T, 0.8, 0.6)
    med_infl = 11 + _ar(rng, T, 0.95, 0.15)
    season_push = 1 + 0.35 * cal.tax_season.to_numpy() + 0.2 * cal.festival.to_numpy()

    mk_rows, truth_rows, sales_rows, ext_rows = [], [], [], []
    national_comp = _ar(rng, T, 0.85, 0.08)
    for r in gt.REGIONS:
        w = r["share"]
        comp = np.clip(1 + national_comp + _ar(rng, T, 0.7, 0.07), 0.4, 1.8)
        media_by_channel, adshare = {}, {}
        for ch in gt.CHANNELS:
            cid = ch["id"]
            level = np.exp(_ar(rng, T, 0.6, 0.25))
            if cid == "tv":  # flighted
                offset = rng.integers(0, 10)
                level *= np.where((t + offset) % 10 < 6, 1.45, 0.3)
            elif cid == "youtube":
                offset = rng.integers(0, 13)
                level *= np.where((t + offset) % 13 < 5, 1.7, 0.5)
            elif cid == "print":
                level *= np.where(rng.random(T) < 0.3, 2.3, 0.45)
            elif cid == "outdoor":  # sites are booked in four-week blocks
                level *= np.repeat(rng.choice([0.25, 1.0, 1.8], T // 4 + 1), 4)[:T]
            elif cid == "radio":  # heavier around festivals
                level *= np.where(cal.festival == 1, 1.6, 0.9)
            elif cid == "cinema":  # follows big film releases
                level *= np.where(rng.random(T) < 0.22, 2.8, 0.4)
            spend = ch["base"] * w * season_push * level
            for e in gt.EXPERIMENTS:
                if e["channel"] == cid and e["region"] == r["id"]:
                    i = weeks.get_indexer([pd.Timestamp(e["start"])])[0]
                    spend[i:i + e["weeks"]] = 0

            inc = ch["beta"] * w * saturate(adstock(spend / w, ch["decay"]), ch["half_sat"])
            media_by_channel[cid] = inc

            # Campaigns: each channel promotes three products per quarter.
            prod_spend = {p["id"]: np.zeros(T) for p in PRODUCTS}
            quarters = weeks.to_period("Q").astype(str)
            for q in pd.unique(quarters):
                idx = np.flatnonzero(quarters == q)
                pick_rng = np.random.default_rng([seed, hash_str(cid + q)])
                picks = pick_rng.choice(AFFINITY[cid], size=3, replace=False)
                for pid, frac in zip(picks, (0.5, 0.3, 0.2)):
                    s = spend[idx] * frac
                    prod_spend[pid][idx] = s
                    imp = s * 1e5 / CPM[cid] * 1000 * rng.uniform(0.85, 1.15, len(idx))
                    leads = rng.poisson(s * LEADS_PER_LAKH[cid])
                    apps = rng.binomial(leads, 0.32)
                    for j, k in enumerate(idx):
                        mk_rows.append((
                            weeks[k], r["id"], cid, f"{cid}-{pid}-{q}", pid,
                            round(float(s[j]), 4), int(imp[j]),
                            int(imp[j] * CTR[cid] * rng.uniform(0.8, 1.2)) if cid in CTR else None,
                            int(imp[j] * rng.uniform(0.35, 0.55)),
                            int(leads[j]), int(apps[j]),
                            int(rng.poisson(s[j] * ATTRIB_PER_LAKH[cid])),
                        ))
            stock = np.array([adstock(prod_spend[p["id"]], ch["decay"]) for p in PRODUCTS])
            adshare[cid] = stock / np.maximum(stock.sum(axis=0), 1e-12)
            for k in range(T):
                truth_rows.append((weeks[k], r["id"], cid, float(inc[k])))

        base = gt.BASELINE * w * (1 + gt.WEEKLY_TREND * t) * (1 + r["season"] * np.cos(ang))
        nonmedia = (
            base * (price / 100) ** gt.PRICE_ELASTICITY
            + w * (gt.TAX_SEASON_LIFT * cal.tax_season.to_numpy()
                   + gt.FESTIVAL_LIFT * cal.festival.to_numpy()
                   + gt.FY_END_LIFT * cal.fy_end.to_numpy()
                   - gt.COMPETITOR_PENALTY * (comp - 1)
                   + gt.LATENT_DEMAND_SD_EFFECT * latent)
            + rng.normal(0, gt.NOISE_SHARE * gt.BASELINE * w, T)
        )
        share = np.array([p["share"] * (1 + p["growth"]) ** (t / 52) for p in PRODUCTS])
        share /= share.sum(axis=0)
        units = share * nonmedia + sum(adshare[c] * media_by_channel[c] for c in media_by_channel)
        for i, p in enumerate(PRODUCTS):
            pol = np.maximum(np.round(units[i]), 0).astype(int)
            # Premium excludes GST: remove the tax that price_index includes before the change.
            net = p["premium"] * price / 100 * np.where(cal.gst_exempt == 1, 1 + gt.GST_OLD_RATE, 1.0)
            premium = pol * net
            for k in range(T):
                sales_rows.append((
                    weeks[k], r["id"], p["id"], int(pol[k]), float(premium[k]),
                    float(premium[k] * gt.COMMISSION_RATE), float(net[k]),
                ))

        search = np.clip(50 + 12 * np.cos(ang) + 10 * cal.tax_season.to_numpy()
                         + 6 * latent + rng.normal(0, 2, T), 0, 100)
        for k in range(T):
            ext_rows.append((
                weeks[k], r["id"], int(cal.tax_season[k]), int(cal.fy_end[k]),
                int(cal.festival[k]), int(cal.gst_exempt[k]), float(price[k]),
                float(comp[k]), int(comp[k] > 1.2), float(search[k]), float(med_infl[k]),
            ))

    return {
        "marketing": pd.DataFrame(mk_rows, columns=[
            "week_start", "region_id", "channel_id", "campaign_id", "product_id", "spend_lakh",
            "impressions", "clicks", "reach", "leads", "applications", "attributed_policies"]),
        "sales": pd.DataFrame(sales_rows, columns=[
            "week_start", "region_id", "product_id", "policies_issued", "premium",
            "commission", "avg_premium"]),
        "external": pd.DataFrame(ext_rows, columns=[
            "week_start", "region_id", "tax_season", "fy_end", "festival", "gst_exempt",
            "price_index", "competitor_index", "competitor_campaign", "search_interest",
            "medical_inflation_pct"]),
        "truth": pd.DataFrame(truth_rows, columns=[
            "week_start", "region_id", "channel_id", "incremental_policies"]),
    }


def hash_str(s: str) -> int:
    """Stable across processes (unlike hash())."""
    return int.from_bytes(s.encode()[-8:], "big")
