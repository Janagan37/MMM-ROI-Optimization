# Modelling method

Unit of analysis: region by week (780 rows). Target: new policies issued, divided by the region's
demand share.

```
y_rt / w_r = controls_rt . g + sum_c beta_c * (1 - exp(-adstock_c(spend_rtc / w_r) / k_c))
adstock(t) = spend(t) + decay_c * adstock(t-1)
```

- Controls: region intercepts and seasonality, annual harmonics, trend, tax season, financial
  year-end, festivals, customer price index (includes GST), competitor index, search interest net
  of season.
- `beta_c >= 0`. Decay and `k_c` are fitted with weak generic priors, not the ground truth.
- Uncertainty: 80 moving-block residual bootstrap refits.
- ROMI = (incremental policies × premium × (margin − commission rate) − media spend) / media spend.
- Campaign and product figures are a proportional allocation by adstocked spend.
- Optimizer: greedy marginal allocation over concave response curves, maximising contribution
  within per-channel limits. Uses steady-state weekly spend, so it ignores flight timing.

Leads, clicks and attributed policies are never used as evidence of incrementality.

Results: [EDA](reports/eda.md), [validation](reports/validation.md),
[recommendations](reports/recommendations.md).

## Customer retention (churn) model
`python -m app.pipeline churn` generates 60,000 **synthetic** policies due for renewal (`app/synth/renewals.py`), fits a logistic regression on 75% of them, scores the rest, and stores the data in `mi.policy_renewal` and the results in `mi.churn_report`. It replaces only those two tables.

The leaving drivers and their strengths are assumptions built into the data; only overall retention (about 86% by count) is set near a publicly reported figure. Recovering them shows the method works, not why any real customer leaves. On real data the effects are associations: for example, customers chosen for a renewal call may differ from those not called, so test each action on a random group. Withdrawn products have no renewals and are not modelled.
