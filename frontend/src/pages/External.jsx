import { Card, Load, Page, Table } from "../components/ui.jsx";
import { Lines } from "../components/charts.jsx";
import { num, pivot } from "../format.js";

const COMPONENTS = ["tax season", "festivals", "price and GST", "competitors", "seasonality"];

export default function External({ query }) {
  const series = COMPONENTS.map((c, i) => ({ key: c, name: c, color: `var(--s${i + 1})` }));
  const single = (key, name) => [{ key, name, color: "var(--s1)" }];
  const one = (v) => v.toFixed(2);
  return (
    <Page title="External factors" intro="Demand drivers the model separates out so marketing is not credited for them.">
      <Load path={`external?${query}`}>
        {(d) => (
          <>
            <Card title="Policies per month attributed to non-marketing factors" note="Partial first and last months appear smaller.">
              <Lines data={pivot(d.monthly, "month", "component", "policies")} x="month" series={series} height={320} />
            </Card>
            <Card title="Estimated influence">
              <Table rows={d.factors} columns={[
                { key: "factor", label: "Factor" }, { key: "weekly_policies", label: "Policies per week", num: true, format: num }, { key: "note", label: "Reading" },
              ]} />
            </Card>
            <div className="grid">
              <Card title="Customer price index (incl. GST)"><Lines data={d.indicators} x="week_start" series={single("price_index", "Price index")} format={one} /></Card>
              <Card title="Competitor activity index"><Lines data={d.indicators} x="week_start" series={single("competitor_index", "Activity")} format={one} /></Card>
              <Card title="Search interest"><Lines data={d.indicators} x="week_start" series={single("search_interest", "Interest")} format={one} /></Card>
              <Card title="Medical inflation, %"><Lines data={d.indicators} x="week_start" series={single("medical_inflation_pct", "Inflation %")} format={one} /></Card>
            </div>
            <Card title="Assumptions"><ul>{d.assumptions.map((a) => <li key={a}>{a}</li>)}</ul></Card>
          </>
        )}
      </Load>
    </Page>
  );
}
