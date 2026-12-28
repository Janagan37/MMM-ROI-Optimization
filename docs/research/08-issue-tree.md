# Issue tree

**Root question:** How can Star Health get more profitable health policies from its marketing budget, and keep them?

Three levels: branch, sub-issue, question to answer. Each branch has one hypothesis in [09-hypotheses.md](09-hypotheses.md).

```mermaid
flowchart LR
  R["More profitable policies<br/>from the marketing budget"]
  R --> A["A. Measurement"]
  R --> B["B. Allocation"]
  R --> C["C. Lead conversion"]
  R --> D["D. Product focus"]
  R --> E["E. Retention"]
  A --> A1["Attribution bias"]
  A --> A2["Outside factors"]
  B --> B1["Channel mix"]
  B --> B2["Total budget"]
  C --> C1["Lead quality"]
  C --> C2["Follow-up"]
  D --> D1["Product economics"]
  D --> D2["Demand fit"]
  E --> E1["Who leaves"]
  E --> E2["What keeps them"]
```

## Full tree

| Level 1 | Level 2 | Level 3 question | Answered in this build? |
|---|---|---|---|
| **A. Do we know what marketing causes?** | A1 Attribution bias | A1.1 Which channels get more credit than they cause? | Partly: mix model against simulated attribution |
| | | A1.2 Which channels get no click credit at all? | Yes: TV, print, outdoor, radio, cinema |
| | A2 Outside factors | A2.1 How much comes from season, tax period and festivals? | Yes, on synthetic data |
| | | A2.2 What did price, GST and competitors change? | Partly: GST estimate is indicative |
| **B. Is the money in the right places?** | B1 Channel mix | B1.1 Which channels return most on the next rupee? | Yes |
| | | B1.2 Which channels are saturated? | Yes: response curves |
| | B2 Total budget | B2.1 What happens at 70% to 130% of today's budget? | Yes: scenarios |
| | | B2.2 Where does the next rupee lose money? | Yes, at the assumed margin |
| **C. Are leads turned into policies?** | C1 Lead quality | C1.1 Do channels differ in lead-to-policy rate? | No: synthetic rates are alike by design |
| | | C1.2 Which campaigns bring leads that do not buy? | No: needs lead-level data |
| | C2 Follow-up | C2.1 Does response time change conversion? | No: not in the data |
| | | C2.2 Do agent and online journeys convert differently? | No |
| **D. Are we promoting the right products?** | D1 Product economics | D1.1 Which products give most contribution per policy? | Yes, with assumed margin |
| | | D1.2 Which keep their customers? | Partly: renewal sample |
| | D2 Demand fit | D2.1 Where is demand growing? | Yes, on synthetic data |
| | | D2.2 What do customers search and complain about? | Partly: sample posts and keywords |
| **E. Are customers staying?** | E1 Who leaves | E1.1 Which events precede leaving? | Yes: churn model |
| | | E1.2 Which customers are most at risk now? | Partly: risk deciles, no live list |
| | E2 What keeps them | E2.1 Does contact before renewal cause renewal? | No: needs a randomised test |
| | | E2.2 Would instalments or smaller price rises help? | Estimate only; needs a test |
