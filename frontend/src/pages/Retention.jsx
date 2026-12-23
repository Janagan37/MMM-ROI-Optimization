import { Card, Load, Page, Table, Tiles } from "../components/ui.jsx";
import { Bars, Pairs } from "../components/charts.jsx";
import { crore, num, pct } from "../format.js";

const points = (v) => `${v > 0 ? "+" : ""}${(v * 100).toFixed(1)} pts`;
const share = (v) => pct(v, 1);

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
              <Card title="What changes the chance of leaving" note="Percentage points, holding everything else the same. Red raises the risk, blue lowers it. On real data this shows association, not proof of cause.">
                <Bars data={r.drivers} label="driver" value="effect" name="Change in chance of leaving" format={points}
                  color={(d) => (d.effect > 0 ? "var(--s8)" : "var(--s1)")} />
                <Table rows={r.drivers} columns={[
                  { key: "driver", label: "Driver" },
                  { key: "effect", label: "Model estimate", num: true, format: points },
                  { key: "true_effect", label: "Value built into the data", num: true, format: points },
                ]} />
              </Card>
              <Card title="Customers each action would keep" note="Model estimates, one action at a time. They overlap, so do not add them up. Costs are not included, and each action should be tested on a group first.">
                <Bars data={r.actions} label="action" value="customers_kept" name="Customers kept" />
                <Table rows={r.actions} columns={[
                  { key: "action", label: "Action" },
                  { key: "customers_kept", label: "Customers kept", num: true, format: num },
                  { key: "share_of_leavers", label: "Share of leavers", num: true, format: share },
                ]} />
              </Card>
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
