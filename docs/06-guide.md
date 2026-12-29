# How the platform works

**All sales, spend, social and renewal data is synthetic (made up to test the method).** Only the competitor facts and the research reports come from public sources. Nothing here is a Star Health figure.

## 1. Architecture

```mermaid
flowchart TB
  U[Browser] --> FE["React + Vite, port 5173<br/>landing page and 11 dashboard pages"]
  FE -->|"/api requests"| API["FastAPI, port 8000<br/>routes + response cache"]
  API --> AN["Analytics<br/>ROI, scores, optimizer, sentiment"]
  AN --> DB[("PostgreSQL<br/>schema mi")]
  PL["Pipeline: python -m app.pipeline<br/>generate, clean, load, train, churn"] --> DB
  REF["competitor_facts.csv<br/>public sources"] --> PL
  PL --> TR[("schema synthetic_truth<br/>known answers, for checking only")]
```

## 2. Workflow: from data to advice

```mermaid
flowchart LR
  A[Generate synthetic data<br/>with known effects] --> B[Clean<br/>names, duplicates, units]
  B --> C[(PostgreSQL)]
  C --> D[Weekly region panel]
  D --> E[Fit mix model]
  E --> F[Validate<br/>holdout, bootstrap, geo tests]
  F --> G[(Curves and contributions)]
  G --> H[ROI and scores]
  G --> I[Budget optimizer]
  H --> J[Recommendations]
  I --> J
  A --> K[Churn model]
  K --> L[Retention page]
```

## 3. Where the data comes from

| Data | Source today | Real source later |
|---|---|---|
| Marketing spend, impressions, clicks, leads | `app/synth/generate.py`, weekly by region and campaign, 11 channels | Ad platforms, media agency plans and invoices |
| Policies, premium, commission | Same generator | Policy administration system, finance |
| Price index, festivals, tax season, competitor activity | Same generator | Price tables, calendar, ad monitoring |
| Search interest, social posts | `app/synth/social.py` | Google Trends export, social listening |
| Renewals | `app/synth/renewals.py`, 60,000 policies | Renewal, claims and complaints records |
| Competitor facts | `backend/data/reference/competitor_facts.csv`, public pages with links | Same, refreshed by hand |

The raw marketing file is deliberately dirtied (wrong channel names, duplicates, rupees entered as lakh, missing reach) so the cleaning step has real work. The last load normalised 258 names, removed 171 duplicates and converted 12 unit errors.

## 4. How the analysis works

### 4.1 Marketing mix model
It answers: **of the policies sold, how many did each channel add?**

1. **Carry-over (adstock).** An ad keeps working: `effect this week = spend + decay × last week's effect`.
2. **Diminishing returns (saturation).** `1 − e^(−adstock / scale)`: each extra rupee adds less.
3. **Controls.** Trend, season, tax season, festivals, price, competitors, search demand and region are fitted too, so ads are not credited for them.
4. **Fit.** Weekly policies per region are fitted by least squares. Channel effects cannot be negative. Gentle starting assumptions (priors) guide decay and scale.

### 4.2 Checking the model
| Check | What it does | Latest result |
|---|---|---|
| Holdout | Hide the last 26 weeks, then predict them | 0.8% error |
| Benchmarks | Compare with gradient boosting and last year | 2.8% and 5.6% error |
| Bootstrap | Refit 80 times for uncertainty ranges | Ranges per channel |
| Stability | Refit as more weeks arrive | Model validation page |
| Geo holdout | Switch one channel off in one region | 4 tests; Meta disagrees |
| Recovery | Compare with the known synthetic truth | Small channels are least reliable |

These are best-case results: the synthetic data follows the same curve shapes as the model.

### 4.3 Money
- `contribution per policy = average premium × (margin − commission rate)`; margin is an assumption you can change.
- `ROMI = (extra contribution − media spend) ÷ media spend`
- `cost per extra policy = media spend ÷ extra policies`
- **Next-rupee return:** the same calculation for a 1% increase in today's spend. This, not the average, drives budget moves.
- Commission is never counted as advertising spend.

## 5. How recommendations are made

```mermaid
flowchart TB
  A[Response curve per channel] --> B[Value each curve<br/>policies x contribution]
  B --> C["Optimizer: give each small slice of budget<br/>to the channel that returns most next"]
  C --> D{Change vs today}
  D -->|above +2%| E[Increase]
  D -->|below -2%| F[Reduce]
  D -->|otherwise| G[Hold, not listed]
  E --> H{Width of 90% range<br/>divided by estimate}
  F --> H
  H -->|under 0.35| I[High confidence]
  H -->|under 0.8| J[Medium]
  H -->|0.8 or more| K[Low: run a geo test first]
```

- The defaults keep today's total budget and change no channel by more than 30%. Items are ordered by the size of the money moved.
- One product item is added: the highest **opportunity score** = demand growth 35%, marketing efficiency 25%, unit contribution 20%, search interest 20%.
- **Channel score** = next-rupee return 35%, average ROMI 30%, certainty 25%, scale 10%.
- Every score is scaled against fixed limits shown on screen, so adding an item does not move the others.

Geo tests also count: if a test puts the model outside the measured range, confidence drops to low and the advice is to repeat the test. A test consistent with the model is noted. Tables on the dashboard have a **Download CSV** button.

## 6. Page by page

Filters (dates, region, product, channel, campaign) are sent to the API, which applies the ones that make sense for the page.

| Page | Question it answers | Data used | How it is worked out | What to do with it |
|---|---|---|---|---|
| Landing `/` | What is this? | Overview, channels, model, recommendations | Live curve: you move spend, the model's formula updates | Get the idea, then open the dashboard |
| Executive overview `/overview` | What did we sell and what did marketing add? | Sales, contributions, breakdown by driver | Totals, ROMI, cost per extra policy, average weekly policies per driver | Read the health of the whole business |
| Insurance products `/products` | Which products deserve support? | Sales, spend, search interest, catalogue | Growth = last 52 weeks against the 52 before; opportunity score | Choose what to promote |
| Marketing channels `/channels` | What does each channel do and cost? | Marketing facts, curves | Funnel table, channel score, response curves | See which channels are near their limit |
| ROI and contribution `/roi` | What paid off? | Contributions, unit economics, geo tests | ROMI with range, next-rupee return, by campaign and region | Find losers and winners |
| Competitor intelligence `/competitors` | What are other insurers doing? | Public facts only | Listed with source link, date and verification status; no modelling | Context; verify before quoting |
| Policy history `/policy` (search box at the top of every page) | What has happened to this one policy? | Sales, spend, renewals, product list | Totals, monthly timeline with seasons and GST, promotions by quarter and channel, regions, renewals. Covers the data only, Dec 2023 to Dec 2026 | Review one policy before planning its promotion |
| Settings `/settings` (profile and help included) | Who am I, how should it look, what do the words mean? | This browser only | Name and role shown in the top bar; text size; starting values for the budget sliders; word list. There is no sign-in or user account | Set up the screen for yourself |
| External factors `/external` | What moved sales besides ads, and how did each policy do in each season? | Model breakdown, external indicators | Each factor's share of policies; GST effect is indicative. The season report shows one policy's average week in tax season, festival weeks and other weeks; extra policies are shared by spend, not measured per policy | Avoid crediting ads for season or tax |
| Social and search `/trends` | What do people search and complain about? | Keywords, posts | Year-on-year keyword growth; word-list sentiment; theme matching | Spot service and product issues |
| Customer retention `/retention` | Who leaves, and what would keep them? | Renewals | Logistic regression; change in leaving chance per driver; action estimates | Test actions on a random group |
| Budget optimization `/budget` | Where should money go? | Curves and uncertainty samples | Optimizer with your budget, limit and margin; 70% to 130% scenarios | Plan, then phase in |
| Recommendations `/recommendations` | What should we do next? | Optimizer and scores | Section 5 | Act on high confidence, test low |
| Model validation `/validation` | Can we trust it? | Model report | Section 4.2 | Check before acting |

Attribution figures on the channels page are platform claims. They are not proof of cause and are kept apart from the model's extra policies.

## 7. What happens when a page opens

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as FastAPI
  participant D as PostgreSQL
  B->>A: GET /api/roi?region=S
  A->>D: which model run is current?
  alt already worked out
    A-->>B: cached answer
  else not yet
    A->>D: read filtered rows and curves
    A->>A: calculate ROI and ranges
    A-->>B: JSON
  end
  B->>B: draw charts and tables
```

The budget page sends its sliders to `POST /api/optimize` and is recalculated each time. The retention page reads stored results.

**Try your own plan** (on the budget page, `POST /api/compare-plan`): type a weekly spend per channel and see it beside today and the recommendation, judged by the same model. The verdict is "better" or "worse" only when the difference holds across the model's resampled curves, "too close to call" otherwise, and "not enough evidence" when a spend is above or below anything in the past data. When your total differs from the recommendation, it also shows what the best split of your own total would earn.

**Renewal test planner** (on the retention page, `GET /api/retention-plan?size=N`): scores a synthetic set of 20,000 customers due for renewal, takes the `N` riskiest and splits each pair of similar risk at random into "contact" and "hold back". It shows the customers needed in each group (80% power, 5% significance), the number expected to be kept, and a CSV of the list. It needs fewer customers than hypothesis H5 estimates, because H5 assumes an average group and the planner picks high-risk customers, where the expected change is larger.

## 8. Running it

```bash
scripts/setup.sh                      # first time
cd backend && .venv/bin/python -m app.pipeline all
cd .. && scripts/dev.sh               # API on 8000, dashboard on 5173
```

## 9. To use it for real
Replace the generators with real extracts in the same columns, set the true contribution margin, retrain, repeat the checks, and run geo tests before moving budget. Related: [data](03-data.md), [model](04-model.md), [architecture notes](02-architecture.md).

## One-file summary to share

`cd backend && .venv/bin/python -m app.summary` writes `docs/reports/summary_dashboard.html`. It opens in any browser without the app running. It is a snapshot, so run it again after the data or model changes.
