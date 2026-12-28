# AS-IS, TO-BE and gap analysis

**Status: draft for discussion.** All numbers are from the project's **synthetic** data (calendar year 2026), not from Star Health. The AS-IS process and stakeholder map are **assumptions** to confirm in interviews; only the first pain point comes from the project brief. Targets are proposals.

## 1. AS-IS process (assumed)

```mermaid
flowchart LR
  A["Annual budget set<br/>from last year"] --> B["Channel teams<br/>and agencies spend"]
  B --> C["Platforms report<br/>clicks, leads, attribution"]
  C --> D["Manual spreadsheet<br/>consolidation"]
  D --> E["Review meeting"]
  E --> F["Budget moved on<br/>cost per lead"]
  F --> B
  S["Policy and premium data"] -. "not linked to spend" .-> E
  R["Renewal data"] -. "handled separately" .-> E
```

## 2. TO-BE process

```mermaid
flowchart LR
  A["Weekly data load:<br/>spend, leads, policies"] --> B["Automated checks<br/>and cleaning"]
  B --> C["Monthly model refresh"]
  C --> D["Validation:<br/>holdout and geo tests"]
  D --> E{"Trusted?"}
  E -->|No| F["Run a geo test<br/>or fix data"]
  F --> C
  E -->|Yes| G["Budget scenarios<br/>and recommendations"]
  G --> H["Marketing and finance<br/>approve"]
  H --> I["Phased rollout"]
  I --> A
```

The dashboard covers cleaning, modelling, scenarios and recommendations on synthetic data. Automated weekly loading, scheduled refresh and an approval workflow are **not built**.

## 3. Stakeholder map (assumed)

| Stakeholder | Interest | Influence | Needs from the solution | Engagement |
|---|---|---|---|---|
| Marketing leadership | High | High | Budget split and expected return | Manage closely; monthly review |
| Finance | High | High | Margin, commission treatment, sign-off | Manage closely |
| Channel managers and agencies | High | Medium | Scale, hold or cut; fair measurement | Involve in test design |
| Data and IT | Medium | High | Source access, pipeline, security | Keep satisfied |
| Sales and agent network | Medium | Medium | Lead quality and follow-up | Consult |
| Customer retention team | High | Medium | Who is at risk and what to do | Involve in renewal tests |
| Product team | Medium | Medium | Which products to promote | Consult |
| Compliance and privacy | Medium | High | Consent and lawful use of data | Consult before any data load |

## 4. Key pain points

| # | Pain point | Effect | Basis |
|---|---|---|---|
| P1 | Spend is judged on leads, clicks and platform attribution | Credit is not the same as policies caused | Project brief |
| P2 | Offline channels have no click trail | TV, print, outdoor, radio and cinema look like they produce nothing | How attribution works |
| P3 | Spend, policy and renewal data are not joined | Return per channel cannot be calculated | Assumed |
| P4 | No planned experiments | Model results cannot be confirmed | Assumed |
| P5 | Season, tax and price changes are mixed with ad effects | Ads get credit or blame wrongly | Assumed |
| P6 | Acquisition and renewal are managed separately | Cheap policies that lapse look good | Assumed |

## 5. KPI tree, baselines and targets

```mermaid
flowchart TB
  N["Net contribution from marketing<br/>= incremental contribution - media spend"]
  N --> A["Incremental contribution"]
  N --> B["Media spend"]
  A --> A1["Incremental policies"]
  A --> A2["Contribution per policy"]
  A1 --> A11["Leads x lead-to-policy rate"]
  A2 --> A21["Premium, margin, commission"]
  A2 --> A22["Renewal rate"]
  B --> B1["Channel mix"]
```

| KPI | Baseline (synthetic, 2026) | Proposed 12-month target | Note |
|---|---|---|---|
| Net contribution from marketing | Rs 124.4 crore | Rs 135 crore | Optimizer estimates about Rs 11 crore a year more |
| ROMI | 52% | 56% | Same spend, better mix |
| Media spend | Rs 241.2 crore | No increase | |
| Incremental policies | 697,606 | Above baseline | Confirm after the pilot |
| Cost per incremental policy | Rs 3,458 | Rs 3,300 or lower | |
| Share of policies caused by marketing | 38.6% of 1,806,631 | Track only | Depends on the model |
| Renewal rate (renewal sample) | 85.8% | 87% | Test before committing |
| Model holdout error | 0.8% | Below 10% on real data | Synthetic result is a best case |
| Geo tests | 1 of 4 clearly agrees (TV); 1 disagrees (Meta); 2 inconclusive | At least 2 agree, no open disagreement | |
| Model refresh | On demand | Monthly | |

Set real baselines from Star Health data before agreeing any target.

## 6. Gap analysis

| Area | AS-IS | TO-BE | Gap | Action | Priority |
|---|---|---|---|---|---|
| Data | Separate spreadsheets (assumed) | One weekly dataset | No pipeline from real sources | Agree data request and templates | P1 |
| Measurement | Platform attribution | Incremental effect | No real-data model | Pilot the mix model on 2 to 3 years of data | P1 |
| Validation | None (assumed) | Geo test calendar | No test design or owner | Plan two tests each half-year | P1 |
| Budgeting | Last year plus judgement (assumed) | Scenario-based | No finance-approved margin | Agree margin and commission rules | P1 |
| Privacy | Not reviewed for this use | Documented consent and access | No review yet | Compliance review before data load | P1 |
| Retention | Separate (assumed) | Risk list with tested actions | No real renewal data | Randomised contact test | P2 |
| Lead handling | Not measured | Lead-to-policy tracked | Lead IDs not joined to policies | Add campaign ID to CRM | P2 |
| Operations | Manual | Scheduled refresh and monitoring | Not built | Automate after the pilot | P3 |

Related: [issue tree](08-issue-tree.md), [hypotheses](09-hypotheses.md), [solution blueprint](10-solution-blueprint.md).
