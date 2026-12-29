# 11. Project plan

## Objective

**Win more additional, profitable health policies and improve renewals within the marketing budget.**

A marketing decision support platform: **measure, suggest, compare, test, decide.** People make the final decision.

All results in the demo come from synthetic data. They are not Star Health's real figures.

## Modules and status

"Partly" means some of the module works today.

### 1. Marketing effectiveness

| Item | Status | Note |
|---|---|---|
| Carry-over (adstock) and diminishing returns | Built | |
| Season, festivals, tax season, price, competitor index, search demand, region | Built | A channel's response curve is shared by all regions, scaled by region size |
| Baseline and additional policies, channel contribution, return on the next rupee, uncertainty ranges | Built | |
| Check against weeks the model has not seen | Built | |
| Agent and distribution activity, product changes | Missing | Needs data; leaving them out can credit marketing with sales that agents made |
| Interactions between channels | Later | Adds many estimates to two or three years of weekly data; add only if tests show a need |

### 2. Budget optimization

| Item | Status | Note |
|---|---|---|
| Split by contribution, not policy count | Built | Contribution uses one assumed margin |
| Total budget, one change limit for all channels, budget from 70% to 130% | Built | |
| Current, recommended and user's own plan side by side | Partly | User's own plan is designed, not built |
| Minimum and maximum per channel, region and product limits | Missing | |
| Low-confidence channels limited in the optimizer | Missing | Confidence is shown on recommendations today |

### 3. Customer retention

| Item | Status | Note |
|---|---|---|
| Chance of not renewing, main reasons | Built | |
| Contact and hold-back test planner | Built | Measures whether contact changes renewal |
| Low, medium and high risk groups; expected lost premium | Missing | |
| Contact cost and net value of contacting | Missing | Needs cost per contact |
| Link between the channel that won a customer and their renewal | Missing | Needs channel recorded on each policy |

### 4. Testing and validation

| Item | Status | Note |
|---|---|---|
| Regional test results compared with the model | Partly | Synthetic test results; they lower confidence when they disagree |
| Choose test and comparison regions, check they moved alike beforehand | Missing | |
| Record what changed, how long, result with range | Missing | |
| Watch for spillover between regions | Missing | |

### 5. Market intelligence

| Item | Status | Note |
|---|---|---|
| Competitor facts with source and verification status | Built | |
| Competitor activity timeline | Missing | Each event: source link, publication date, date seen, status |
| Website visits, quote requests and sales before, during and after a promotion | Missing | Compare with regions or pages not promoted |
| News and government flags | Missing | A person reviews each; record impact confidence |

Seeing a competitor's advertisement does not show how many it reached or whether it worked. Anything not
public is shown as "not available".

News flags follow this order: announcement, possible impact, human approval, scenario, updated recommendation.
A confirmed official notice with an effective date ranks above press speculation.

### 6. Governance and monitoring

| Item | Status | Note |
|---|---|---|
| Reason, confidence and next step on each recommendation | Built | |
| Model runs saved with date | Partly | Data period and assumptions to be recorded with each recommendation |
| Data cleaning checks | Partly | Spend data only |
| Alerts for missing data, unstable estimates and falling accuracy | Missing | |
| Who approved or rejected, and what happened afterwards | Missing | Needs user sign-in |

## Policy profitability

The demo values a policy as premium × (margin − commission), with the same margin for every product.
To judge real profitability, add by product:

- claim costs
- renewal rate over several years
- cost to acquire and to retain a customer

Until then, rankings by policy are provisional.

## Order of work

| Phase | Work | Done when |
|---|---|---|
| 1 | Compare your own plan, for channels, with 70% to 130% budget scenarios | A user's plan shows beside today and the recommendation |
| 2 | Website promotion analysis; profitability inputs by product | Figures show beside a comparison group; margin can differ by product |
| 3 | Competitor timeline; news and government flags | Each item has a source, dates and a reviewer's decision |
| 4 | Load Star Health data and check the models | Models are tested on periods they have not seen |
| 5 | Regional and renewal tests | Measured results are compared with predictions and the plan updated |

**Run alongside every phase:** a fixed input format for real data, data quality checks and model monitoring.
Building these now avoids large changes when real data replaces the synthetic data.

Phases 4 and 5 depend on data and approvals.

## Data needed from Star Health

| Data | Detail |
|---|---|
| Marketing spend | Weekly, by channel and region, for two to three years; sales commissions kept separate |
| Leads and policies | Weekly, by channel, region and product |
| Agent and distribution activity | Weekly, by region |
| Claims | Cost by product |
| Renewals | Due date, outcome, contact history and cost, claims and complaints |
| Website analytics | Visits, quote requests and purchases, by page and region |
| Price, product and tax changes | Effective dates; confirm how tax changes apply before using them |

Two to three years gives about 104 to 156 weeks. That supports a first model but does not by itself make it
reliable; spend also has to vary enough.

Customer data needs an approved purpose, consent where required, restricted access and handling that follows the
Digital Personal Data Protection Act.

## Risks

| Risk | What we do |
|---|---|
| More policies but less profit | Optimize contribution; add claim costs and renewals |
| Unstable estimates | Show ranges, set a confidence threshold, test before moving budget |
| Model weak for some channels (email, print and SMS in the demo) | Do not move large sums without a test |
| Several channels reaching the same customer, attribution mistaken for added sales | Use model and test results for budgets |
| Renewal predictions wrong on new data | Check on a later period than the one used to build the model |
| Test regions affect each other | Choose separated regions and monitor exposure |
| News effect is a judgement | Record who set it; show the plan with and without it |
| Unauthorised use of customer data | Access control and approved purposes |
| Data not shared | Keep the demo on synthetic data and say so |

## Questions for the Star Health team

1. Which outcome matters most: new policies, premium, contribution or long-term customer value?
2. Can we get weekly spend, policy and renewal data by region and channel?
3. Will you allow regional marketing tests and a group left uncontacted at renewal?
4. Who reviews news flags and approves budget changes?

Without real data we can keep building the prototype, but we cannot claim it measures Star Health's marketing.

## Related documents

- [07. AS-IS, TO-BE and gaps](07-as-is-to-be-gap.md)
- [08. Issue tree](08-issue-tree.md)
- [09. Hypotheses](09-hypotheses.md)
- [10. Solution blueprint](10-solution-blueprint.md)
