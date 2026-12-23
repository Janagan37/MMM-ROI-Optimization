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
