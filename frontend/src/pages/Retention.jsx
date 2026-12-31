import { useState } from "react";
import { Card, Load, Page, Table, Tiles } from "../components/ui.jsx";
import { Bars, Pairs } from "../components/charts.jsx";
import { crore, num, pct } from "../format.js";

const points = (v) => `${v > 0 ? "+" : ""}${(v * 100).toFixed(1)} pts`;
const share = (v) => pct(v, 1);

function TestPlanner() {
  const [size, setSize] = useState(5000);
  return (
    <Card title="Plan the next renewal test" note="The riskiest customers due are split at random within pairs of similar risk. Contact one group, leave the other, and compare who renews. Expected results are model estimates on synthetic data.">
      <label className="inline">
        Customers in the test
        <select value={size} onChange={(e) => setSize(Number(e.target.value))}>
          {[1000, 2000, 5000, 10000].map((n) => <option key={n} value={n}>{num(n)}</option>)}
        </select>
      </label>
      <Load path={`retention-plan?size=${size}`}>
        {(t) => (
          <>
            <Tiles items={[
              ["In each group", num(t.per_group), `from ${num(t.due)} customers due`],
              ["Needed in each group", t.needed_per_group ? num(t.needed_per_group) : "—", t.enough ? "this test is large enough" : "too small to show the effect reliably"],
              ["Expected to leave", `${share(t.risk_not_contacted)} → ${share(t.risk_contacted)}`, "without contact, then with it"],
              ["Customers kept", num(t.expected_kept), `${crore(t.premium_kept)} yearly premium, before contact costs`],
            ]} />
            <p className="note">First 20 customers below. The download has all {num(t.customers.length)}.</p>
            <Table rows={t.customers.slice(0, 20)} all={t.customers} columns={[
              { key: "policy_id", label: "Policy" },
              { key: "group", label: "Group" },
              { key: "risk", label: "Chance of leaving", num: true, format: share },
              { key: "product_id", label: "Product", format: (id) => t.products[id] ?? id },
              { key: "age", label: "Age", num: true },
              { key: "claim", label: "Claim" },
              { key: "premium", label: "Yearly premium (Rs)", num: true, format: num },
            ]} />
          </>
        )}
      </Load>
    </Card>
  );
}

function Priority() {
  const [typed, setTyped] = useState("50");
  const cost = Number(typed) >= 0 && typed !== "" ? Math.min(Number(typed), 100000) : 50;
  return (
    <Card title="Risk segments and whom to contact first" note="High risk is 30% or more chance of leaving, medium 15% to 30%. Value of a contact = fall in the chance of leaving × premium × assumed margin, less the cost of the contact. First year only. Model estimates on synthetic data.">
      <label className="inline">Cost of one contact, ₹ (assumption)
        <input type="number" min="0" max="100000" value={typed} onChange={(e) => setTyped(e.target.value)} />
      </label>
      <Load path={`retention-plan?size=1000&contact_cost=${cost}`}>
        {(t) => (
          <>
            <Table sortable={false} rows={t.segments} columns={[
              { key: "segment", label: "Risk segment" },
              { key: "customers", label: "Customers due", num: true, format: num },
              { key: "risk", label: "Average chance of leaving", num: true, format: (v) => (v === null ? "n/a" : share(v)) },
              { key: "premium_at_risk", label: "Premium at risk", num: true, format: crore },
              { key: "worth_contacting", label: "Worth contacting", num: true, format: num },
              { key: "net_value", label: "Net value of contacting", num: true, format: crore },
            ]} />
            <p className="note">{num(t.worth_contacting)} of {num(t.due)} customers are worth contacting at this cost. The 200 most valuable, in order:</p>
            <Table search pageSize={15} rows={t.priority} columns={[
              { key: "policy_id", label: "Policy" },
              { key: "segment", label: "Risk" },
              { key: "risk", label: "Chance of leaving", num: true, format: share },
              { key: "premium_at_risk", label: "Premium at risk (Rs)", num: true, format: num },
              { key: "net_value", label: "Net value of contact (Rs)", num: true, format: num },
              { key: "reasons", label: "Why this risk", wide: true },
            ]} />
          </>
        )}
      </Load>
    </Card>
  );
}

export default function Retention() {
  return (
    <Page title="Customer retention" intro="Who does not renew, what goes with it, and which actions would keep more customers. Synthetic policies: these are not Star Health customers or findings.">
      <Load path="churn">
        {(r) => {
          const groups = (rows, name = (g) => g) => rows.map((g) => ({ ...g, group: name(g.group) }));
          return (
            <>
              <Tiles items={[
                ["Did not renew", share(r.left_share), `of ${num(r.policies)} policies due`],
                ["Yearly premium lost", crore(r.premium_lost), "from those who left"],
                ["Ranking accuracy (AUC)", r.test_auc.toFixed(2), "unseen policies; 0.5 is a coin toss, 1 is perfect"],
                ["Riskiest tenth", share(r.risk_deciles[0].actual), `against ${share(r.risk_deciles.at(-1).actual)} in the safest tenth`],
              ]} />
              <Card title="Factors associated with non-renewal" note="Percentage points, holding everything else the same. Red raises the risk, blue lowers it. On real data this shows association, not proof of cause.">
                <Bars data={r.drivers} label="driver" value="effect" name="Change in chance of leaving" format={points}
                  color={(d) => (d.effect > 0 ? "var(--s8)" : "var(--s1)")} />
                <Table fold rows={r.drivers} columns={[
                  { key: "driver", label: "Driver" },
                  { key: "effect", label: "Model estimate", num: true, format: points },
                  { key: "true_effect", label: "Value built into the data", num: true, format: points },
                ]} />
              </Card>
              <Card title="Customers each action would keep" note="Model estimates, one action at a time. They overlap, so do not add them up. Costs are not included, and each action should be tested on a group first.">
                <Bars data={r.actions} label="action" value="customers_kept" name="Customers kept" />
                <Table fold rows={r.actions} columns={[
                  { key: "action", label: "Action" },
                  { key: "customers_kept", label: "Customers kept", num: true, format: num },
                  { key: "share_of_leavers", label: "Share of leavers", num: true, format: share },
                ]} />
              </Card>
              <Priority />
              <TestPlanner />
              <Card title="Predicted against actual, by risk tenth" note="Tenth 1 is the riskiest. Close bars mean the scores can be trusted to choose whom to contact first.">
                <Pairs data={r.risk_deciles.map((d) => ({ ...d, name: `Tenth ${d.decile}` }))} x="name" format={share} series={[
                  { key: "predicted", name: "Predicted", color: "var(--s1)" },
                  { key: "actual", name: "Actual", color: "var(--s2)" },
                ]} />
              </Card>
              <div className="grid">
                <Card title="Share leaving, by claim outcome"><Bars data={r.by_claim} label="group" value="left_share" name="Left" format={share} /></Card>
                <Card title="Share leaving, by age"><Bars data={r.by_age} label="group" value="left_share" name="Left" format={share} /></Card>
              </div>
              <Card title="Share leaving, by product" note="Differences come from the age and claim mix in this synthetic data. Withdrawn products have no renewals to study.">
                <Bars data={groups(r.by_product, (id) => r.products[id] ?? id)} label="group" value="left_share" name="Left" format={share} />
              </Card>
            </>
          );
        }}
      </Load>
    </Page>
  );
}
