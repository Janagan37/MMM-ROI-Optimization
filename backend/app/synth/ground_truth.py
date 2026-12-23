"""Ground truth for the SYNTHETIC dataset. Fixed before any row is generated.

Nothing here is Star Health data. Money is in INR lakh (100 lakh = 1 crore) per week,
national level. Weekly incremental policies of channel c in region r:

    beta_c * w_r * (1 - exp(-(adstock(spend_rt / w_r, decay_c)) / half_sat_c))

`half_sat` is the saturation scale constant c (63% of the maximum is reached at x = c).
"""

CHANNELS = [
    # id, name, base weekly spend, true decay, true half_sat, true beta (max weekly policies)
    {"id": "google", "name": "Google Ads", "base": 60, "decay": 0.30, "half_sat": 103, "beta": 4900},
    {"id": "meta", "name": "Meta Ads", "base": 45, "decay": 0.40, "half_sat": 90, "beta": 3100},
    {"id": "youtube", "name": "YouTube", "base": 35, "decay": 0.50, "half_sat": 84, "beta": 1350},
    {"id": "tv", "name": "Television", "base": 150, "decay": 0.65, "half_sat": 514, "beta": 7100},
    {"id": "print", "name": "Print", "base": 30, "decay": 0.55, "half_sat": 80, "beta": 840},
    {"id": "affiliate", "name": "Affiliate marketing", "base": 30, "decay": 0.20, "half_sat": 45, "beta": 2200},
    {"id": "email", "name": "Email", "base": 4, "decay": 0.15, "half_sat": 5.6, "beta": 430},
    {"id": "sms", "name": "SMS", "base": 5, "decay": 0.10, "half_sat": 6.7, "beta": 280},
    {"id": "radio", "name": "Radio", "base": 18, "decay": 0.35, "half_sat": 33, "beta": 960},
    {"id": "outdoor", "name": "Outdoor", "base": 40, "decay": 0.70, "half_sat": 160, "beta": 1600},
    {"id": "cinema", "name": "Cinema", "base": 10, "decay": 0.45, "half_sat": 22, "beta": 340},
]

REGIONS = [
    # id, name, share of baseline demand, annual seasonality amplitude
    {"id": "N", "name": "North", "share": 0.22, "season": 0.10},
    {"id": "S", "name": "South", "share": 0.34, "season": 0.06},
    {"id": "E", "name": "East", "share": 0.14, "season": 0.08},
    {"id": "W", "name": "West", "share": 0.22, "season": 0.09},
    {"id": "C", "name": "Central", "share": 0.08, "season": 0.12},
]

# Non-media effects, national weekly policies.
BASELINE = 20000
WEEKLY_TREND = 0.0006
PRICE_ELASTICITY = -0.6
TAX_SEASON_LIFT = 1800
FESTIVAL_LIFT = 1200
FY_END_LIFT = 1000
COMPETITOR_PENALTY = 2000  # per +1.0 of competitor activity index
LATENT_DEMAND_SD_EFFECT = 600
NOISE_SHARE = 0.025

# Insurer base-price revisions (ASSUMED, synthetic).
PRICE_REVISIONS = [("2024-07-01", 0.05), ("2025-04-07", 0.04)]

# GST on individual health insurance: 18% -> nil. Publicly reported effective date
# 2025-09-22 (56th GST Council, 3 Sep 2025); verify against the CBIC notification.
# ASSUMPTION: insurers raise base premium 3% to recover lost input tax credit.
GST_EFFECTIVE = "2025-09-22"
GST_OLD_RATE = 0.18
GST_ITC_PASS_THROUGH = 0.03

COMMISSION_RATE = 0.15  # sales-linked, per premium. NOT advertising spend.

# Geo holdout experiments built into the data: channel switched off in one region.
EXPERIMENTS = [
    {"id": "EXP-TV-N", "channel": "tv", "region": "N", "start": "2024-07-15", "weeks": 8},
    {"id": "EXP-META-E", "channel": "meta", "region": "E", "start": "2025-06-02", "weeks": 8},
    {"id": "EXP-OOH-S", "channel": "outdoor", "region": "S", "start": "2025-02-03", "weeks": 8},
    {"id": "EXP-GOOG-W", "channel": "google", "region": "W", "start": "2026-05-04", "weeks": 8},
]
