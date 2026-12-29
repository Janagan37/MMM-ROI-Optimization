import { Card, Load, Page, Table, Tiles } from "../components/ui.jsx";
import { Bars, Lines } from "../components/charts.jsx";
import { crore, num, rupees, signed, wholeMonths } from "../format.js";

export default function Overview({ query, meta }) {
  return (
    <Page title="Executive overview" intro="What was sold, what marketing added on top of baseline demand, and what it returned.">
      <Load path={`overview?${query}`}>
        {({ kpis, monthly, drivers }) => {
          const bars = Object.entries(drivers).filter(([k]) => k !== "unexplained")
            .map(([name, v]) => ({ name, policies: v })).sort((a, b) => b.policies - a.policies);
          return (
            <>
              <Tiles items={[
                ["New policies", num(kpis.policies), "all sales for product and region"],
                ["Incremental policies", num(kpis.incremental_policies), "added by marketing (modelled)"],
                ["Media spend", crore(kpis.media_spend), "excludes commissions"],
                ["ROMI", signed(kpis.romi), "on contribution profit"],
                ["Cost per incremental policy", rupees(kpis.incremental_cac)],
                ["Sales-linked commission", crore(kpis.commission), "reported separately"],
              ]} />
              <Card title="New policies by month" note="Incomplete first and last months are left out.">
                <Lines data={wholeMonths(monthly, meta)} x="month" series={[{ key: "policies_issued", name: "Policies issued", color: "var(--s1)" }]} />
              </Card>
              <Card title="Average weekly policies by driver" note="Date and region filters apply to this chart. Negative bars pull sales down.">
                <Bars data={bars} label="name" value="policies" name="Policies per week" />
                <Table fold columns={[{ key: "name", label: "Driver" }, { key: "policies", label: "Policies per week", num: true, format: num }]} rows={bars} />
              </Card>
            </>
          );
        }}
      </Load>
    </Page>
  );
}
