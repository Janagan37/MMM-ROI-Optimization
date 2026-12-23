# Data requirements, sources and synthetic design

Internal Star Health data is not public and none is used here.

## What a real deployment needs
| Data | Source owner | Grain | Notes |
|---|---|---|---|
| Policies issued, premium | Policy administration | week, region, product | New business only; separate renewals and ports |
| Leads, applications | CRM | week, region, campaign | Needed for funnel and CAC |
| Media spend, impressions, clicks, reach | Ad platforms, media agency, finance | week, region, campaign | Include offline buys |
| Commissions | Finance | week, region, product | Kept out of media spend |
| Margin / expected loss ratio | Actuarial, finance | product | Replaces the 38% assumption |
| Price and product changes | Product | effective date | |
| Region demand base | Population or policy base | region | Replaces the inferred region share |
| Keyword interest | Google Trends export | week, keyword | |
| Reviews and social posts | Permitted APIs and exports | post | Respect site terms; no personal data |
| Competitor information | Official sites, ad libraries | event | Record source and date |

## Collection strategy
Weekly batch extracts into a raw folder, cleaning rules (`app/etl/clean.py`: channel name aliases,
duplicate rows, rupee-for-lakh unit errors), then load. Sites that refuse automated access
(starhealth.in returned HTTP 403) are collected by hand or with permission.

## Synthetic dataset
156 weeks from 25 Dec 2023, 5 regions, 8 products, 11 channels (including radio, outdoor and cinema). Files in `data/synthetic/`, each
named `*_SYNTHETIC.csv`; `raw/` holds the deliberately dirtied marketing extract.

True channel effects are fixed in `app/synth/ground_truth.py` before generation:
`beta * (1 - exp(-adstock(spend) / half_sat))` with geometric adstock.

Built in: tax-season spend and demand peaks, festival and financial year-end lifts, regional
seasonality, two price revisions, competitor activity, latent demand shocks, noise, four geo
holdouts, and commission at 15% of premium.

## Assumptions
| Assumption | Value | Verify with |
|---|---|---|
| GST on individual health insurance 18% to nil | effective 22 Sep 2025 (publicly reported) | CBIC notification |
| Base premium rise after losing input tax credit | 3% | Product and finance |
| Price elasticity of demand | -0.6 | Pricing study |
| Commission rate | 15% of premium | Finance |
| Contribution margin before commission | 38% of first-year premium | Actuarial |
| Renewal value | ignored, so ROMI is first-year only and conservative | Finance |
| Region share of demand | share of policies in the first 26 weeks | Population or policy base |

## Public competitor facts
`backend/data/reference/competitor_facts.csv`, gathered 22 Dec 2026 from search-result summaries.
Each row says it must be checked against its source. Competitor spend, conversions and sales are
marked unavailable.

How offline advertising data is collected and where to get it: [research report](research/offline-advertising-data.md).

Withdrawn and current insurance products compared: [research report](research/old-vs-new-products.md).
