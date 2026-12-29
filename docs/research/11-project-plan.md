# 11. Project plan

## Problem

How can Star Health get more profitable health policies from its marketing budget, and keep them?

## Solution

A decision support platform that measures what each marketing channel adds, suggests where to put the budget,
reviews other people's suggestions, tests changes on a small scale and helps keep customers. People make the
final decision.

**Measure, suggest, compare, test, decide.**

## What exists and what is planned

All results in the demo come from synthetic data. They are not Star Health's real figures.

| Part | What it does | Status |
|---|---|---|
| Channel measurement | Mix model estimates the extra policies from each channel | Built |
| Budget suggestion | Optimizer splits the budget within set limits | Built |
| Renewal risk | Churn model finds customers who may not renew | Built |
| Renewal test planner | Splits high-risk customers into contact and hold-back groups | Built |
| Competitor page | Public facts about competitors, with sources | Built; launch dates and promotion periods to be added |
| Regional tests | Check the model against a real change in spend | Demo with synthetic test results |
| Compare your own plan | A user's budget against the recommendation | Designed, not built |
| Website traffic before and after | Visits, quote requests and sales around a promotion | Planned |
| News and government flags | Announcements reviewed by a person before they affect a plan | Planned |

## Planned features

### A. Compare your own plan

- The user enters weekly spend by channel.
- The page shows today, the recommendation and the user's plan: spend, extra policies with a range, and net contribution.
- It says "too close to call" when the likely ranges overlap heavily.
- It says "not enough evidence" when a spend is outside anything in the past data.
- Channels come first. Retention and products follow.

### B. Website traffic before and after promoting a policy

- Measures: visits to the policy page, quote requests and policies bought.
- Periods: 4 weeks before, during the promotion, and 4 weeks after.
- Compare with regions or pages that were not promoted. A rise on its own does not show the promotion caused it.

### C. News and government flags

1. Add an announcement with its source and date. Automatic collection is a later option.
2. Flag items that may affect demand or advertising rules.
3. A person decides whether it matters, from what date and by how much.
4. Show the plan with and without that assumption.
5. Later, compare what happened with what was assumed.

Check the effective date and business treatment of any tax change before using it.

### D. Competitor launches and promotions

| Detail | Availability |
|---|---|
| Similar policies and launch dates | Mostly public: insurer websites, press releases, IRDAI product filings |
| How long an advertisement ran | Partly: Meta Ad Library and Google Ads Transparency Center, online only |
| Reach of commercial advertisements | Usually not published |
| Website traffic | Rough estimates from paid tools only |

Anything not public is shown as "not available" and never guessed.

## Order of work

| Phase | Work | Done when |
|---|---|---|
| 1 | Compare your own plan, for channels | A user can enter a plan and see it against the recommendation |
| 2 | Website traffic comparison, on sample data | Before, during and after figures show beside a comparison group |
| 3 | News and government flags; competitor launch details | Each item has a source, a date and a reviewer's decision |
| 4 | Load Star Health data and rebuild the models | Results are checked against weeks the model has not seen |
| 5 | Regional test and renewal contact test | Measured results agree or disagree with the model, and the plan is updated |

Phase 4 depends on access to data and can start as soon as it arrives.

## Data needed from Star Health

| Data | Detail |
|---|---|
| Marketing spend | Weekly, by channel and region, for two to three years; sales commissions kept separate |
| Leads and policies | Weekly, by channel, region and product |
| Renewals | Due date, outcome, contact history, claims and complaints |
| Website analytics | Visits, quote requests and purchases, by page and region |
| Price and tax changes | Effective dates |

Customer data needs an approved purpose, consent where required, and handling that follows the Digital Personal
Data Protection Act.

## Risks

| Risk | What we do |
|---|---|
| Too little history, or spend that hardly changes | Report low confidence and test before moving budget |
| Model is weak for some channels (email, print and SMS in the demo) | Do not move large sums on those estimates without a test |
| Attribution mistaken for added sales | Use model and test results for budgets |
| News effect is a judgement | Record who set it, and show the plan with and without it |
| Data not shared | Keep the demo on synthetic data and say so |

## Decisions needed

1. Who can provide the data in the table above?
2. Which regions can be used for a test, and who approves it?
3. Who reviews news and government flags?

## Related documents

- [07. AS-IS, TO-BE and gaps](07-as-is-to-be-gap.md)
- [08. Issue tree](08-issue-tree.md)
- [09. Hypotheses](09-hypotheses.md)
- [10. Solution blueprint](10-solution-blueprint.md)
