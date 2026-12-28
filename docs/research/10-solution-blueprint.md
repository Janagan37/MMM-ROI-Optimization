# Solution blueprint

**Recommendation:** use the marketing mix model to plan the budget, experiments to check and correct it, and attribution only for daily steering inside digital channels.

## 1. Three measurement approaches

| Question | Mix model | Last-click attribution | Experiments only |
|---|---|---|---|
| What it measures | Modelled incremental effect from weekly totals | Which click came before a sale | Causal effect of the thing tested |
| Offline channels | Yes | No | Yes, where regions can be split |
| Causal strength | Moderate; depends on assumptions | Weak | Strong for that test and period |
| All channels at once | Yes | Digital only | No, a few at a time |
| Season, price, competitors | Controlled for | Ignored | Balanced by design |
| Personal data needed | No | Yes, user tracking | No for geo tests |
| Speed | Monthly | Daily | 8 to 12 weeks per test |
| Budget optimisation | Yes, through response curves | Misleading | Only near the levels tested |
| Main weakness | Needs long, varied history | Credits demand that would have come anyway | Costs lost sales; slow coverage |

## 2. What the synthetic data shows (2026)

| Channel | Attributed policies | Mix model incremental |
|---|---|---|
| Affiliate | 132,104 | 59,379 |
| Search | 240,648 | 154,978 |
| Meta | 122,781 | 102,062 |
| Email | 20,971 | 20,882 |
| SMS | 8,199 | 11,470 |
| YouTube | 16,941 | 29,906 |
| TV | 0 | 197,536 |
| Outdoor | 0 | 52,460 |
| Print | 0 | 36,439 |
| Radio | 0 | 26,872 |
| Cinema | 0 | 5,620 |

"Attributed" is **simulated click-based attribution**, standing in for last-click; no real click paths were built. Its bias was set by the generator, so this illustrates the difference and does not measure it.

The mix model can also be wrong. Against the known synthetic truth it was close for TV (-3%), search and Meta (+10%), but far off for email (+59%), print (+49%) and SMS (+43%). One of four geo tests (Meta) disagrees with it.

## 3. Where AI/ML is needed and where it is not

| Component | AI/ML needed? | Method used | Why |
|---|---|---|---|
| Data cleaning | No | Rules | Errors are known and must be auditable |
| Channel effect estimation | **Yes, statistical modelling** | Regression with carry-over and saturation, bootstrap ranges | Many overlapping effects cannot be separated by hand |
| Benchmark forecasting | Optional | Gradient boosting | Checks accuracy; does not explain cause |
| Geo tests | No | Difference-in-differences | Experiment design does the work |
| ROMI and cost per policy | No | Arithmetic | |
| Budget optimisation | No | Greedy allocation on the curves | An exact, explainable method is enough |
| Channel and product scores | No | Weighted scoring | Weights are a business choice |
| Churn risk | **Yes, simple ML** | Logistic regression | Explainable; ranks customers by risk |
| Sentiment and themes | Not now; **yes for real text** | Word lists today; a multilingual classifier later | Real posts mix languages and sarcasm |
| Recommendation text | No | Templates | Figures must be traceable |
| Generative AI | No | Not used | Could draft summaries later; never produce the numbers |

## 4. Blueprint

```mermaid
flowchart LR
  S["Sources: spend, leads,<br/>policies, renewals, external"] --> D["Clean and store"]
  D --> M["Mix model"]
  D --> C["Churn model"]
  G["Geo tests"] --> V["Validate and calibrate"]
  M --> V
  V --> O["Optimizer and scenarios"]
  O --> H["Human approval"]
  C --> H
  H --> P["Phased rollout"]
  P --> D
  A["Platform attribution"] --> T["Daily digital steering only"]
```

Geo results currently lower the confidence of a recommendation. Using them to **calibrate** the model is not built.

## 5. Phases

| Phase | Work | Exit condition |
|---|---|---|
| 1. Data | Collect 2 to 3 years of weekly spend and policies | Spend reconciles with finance |
| 2. Pilot model | Fit and validate on real data | Holdout error below 10% |
| 3. Experiments | Run at least two geo tests | Results agree with the model, or the model is corrected |
| 4. Decisions | Phased reallocation and renewal test | Measured gain against control regions |
| 5. Operate | Scheduled refresh and monitoring | Monthly review in place |

Related: [gap analysis](07-as-is-to-be-gap.md), [hypotheses](09-hypotheses.md), [model](../04-model.md).
