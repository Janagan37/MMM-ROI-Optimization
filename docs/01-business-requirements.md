# Business requirements

## Problem
Marketing spend is judged on leads, clicks and platform attribution. None of these show how many
new health policies each channel actually caused, or where the next rupee should go.

## Objective
Estimate incremental new policies and ROMI by channel, separate marketing from season, price,
tax changes and competitors, and recommend a budget.

## Users and decisions
| User | Decision supported |
|---|---|
| Marketing leadership | Total budget and channel split |
| Channel managers | Scale, hold or cut a channel; which experiments to run |
| Product team | Which products to promote; unmet needs |
| Finance | Contribution profit from marketing; commissions kept separate |

## Requirements and status
| Module | Requirement | Status in this build |
|---|---|---|
| 1 Product research | Catalogue, segments, demand trend, comparison | Built. Names from public search results (unverified); premiums and sales synthetic. Benefits, coverage and price sheets not collected |
| 2 Channel identification | Channels, spend, funnel, product and region links | Built on synthetic data |
| 3 Sales history | Weekly to yearly, region, product, seasonality, conversion | Built on synthetic data |
| 4 ROI and MMM | Adstock, saturation, controls, holdouts, contribution ROMI | Built |
| 5 Competitors | Public offerings, messaging, launches | Partial: a small sourced set. Ad libraries and pricing not collected |
| 6 External factors | Tax season, festivals, GST, competitors, inflation | Built. Economic and regulatory series are limited |
| 7 Social and trends | Keywords, discussions, sentiment | Built on synthetic posts and keyword series |
| 8 Integration and budget | Scores, scenarios, recommendations with reasons | Built |

## Success criteria for a real-data pilot
1. Holdout error (MAPE) on weekly policies below 10%.
2. Effects of the largest channels stable (within ±25%) across refits.
3. At least two geo holdout tests agreeing with the model within their ranges.
4. Finance sign-off on contribution margin and commission treatment.

## Out of scope
Individual-level attribution, real-time bidding, claims or underwriting modelling, renewals.
