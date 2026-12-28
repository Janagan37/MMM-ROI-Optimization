# Hypotheses

One hypothesis for each branch of the [issue tree](08-issue-tree.md). "Current signal" comes from **synthetic** data and proves nothing about Star Health.

| ID | Branch | Hypothesis | Priority |
|---|---|---|---|
| H1 | Measurement | Click-based attribution gives search and affiliate more credit than they cause | P1 |
| H2 | Allocation | Moving budget toward higher next-rupee return raises net contribution at the same spend | P1 |
| H5 | Retention | Contacting customers before renewal reduces leaving | P1 |
| H3 | Lead conversion | Faster lead follow-up raises lead-to-policy conversion | P2 |
| H4 | Product focus | Shifting some promotion to high-contribution products raises contribution per rupee | P3 |

Priority weighs size of effect, ease of testing and data already needed.

## H1. Attribution over-credits click channels

- **Current signal (2026):** attributed against modelled incremental policies: affiliate 132,104 vs 59,379; search 240,648 vs 154,978; Meta 122,781 vs 102,062. The over-crediting was built into the synthetic data, so this only shows the method can detect it.
- **Test:** geo holdout: switch off affiliate, then search, in matched regions for 8 weeks; compare the lost policies with what attribution claims.
- **Data:** weekly spend and policies by region, platform attribution reports, lead source in CRM.
- **If true:** stop setting budgets on attributed cost per policy; use incremental estimates and pay partners on agreed rules.
- **If false:** attribution can serve for week-to-week steering of those channels.

## H2. Reallocation raises net contribution

- **Current signal:** the optimizer, with each channel limited to ±30%, estimates about Rs 11 crore a year more. Next-rupee return is highest for email, SMS and search, and lowest for cinema.
- **Test:** apply the new mix in some regions only for 12 weeks; compare net contribution with matched regions.
- **Data:** actual (invoiced) spend, policies, premium, commission, finance-approved margin.
- **If true:** roll out in phases, refit monthly. Email and SMS are small and uncertain, so raise them in steps.
- **If false:** keep the current mix and check the response curves and margin assumption.

## H3. Faster follow-up converts more leads

- **Current signal:** none. Synthetic lead-to-application rates are about 32% in every channel by design, and response times are not recorded.
- **Test:** randomly assign new leads to a fast follow-up target or the normal process; compare policies issued after 30 days.
- **Data:** lead ID, created and first-contact times, channel, outcome, policy ID.
- **If true:** set a response-time target and route high-intent leads first.
- **If false:** look at price, product fit and lead quality instead.

## H4. Product focus improves return

- **Current signal:** Senior Citizens Red Carpet has the top opportunity score (66 of 100). Product-level marketing effect is a split of channel totals by rule, not separately estimated.
- **Test:** change the product featured in creative in some regions; compare contribution per rupee. Check claims cost and renewal too.
- **Data:** spend and creative by product, policies, premium, claims ratio, renewals.
- **If true:** shift part of the creative and budget to that product.
- **If false:** keep the product mix and do not rely on the score.

## H5. Renewal contact reduces leaving

- **Current signal:** in the synthetic renewal sample 14.2% leave; contact before renewal goes with 5.6 points lower chance of leaving, and a rejected claim with 25 points higher. This is association, not proof of cause.
- **Test:** hold back contact from a random group. To detect a fall from 14.2% to 11.4% (80% power, 5% significance), use about 2,300 customers in each group.
- **Data:** renewal dates, contact log, claims and complaints, renewal outcome, consent.
- **If true:** contact all, highest-risk first; review how rejected claims are explained and appealed.
- **If false:** test instalments and premium-rise limits.
