import { Card, Load, Page, Table } from "../components/ui.jsx";
import { Lines, Multiples } from "../components/charts.jsx";
import { num, pivot, wholeMonths } from "../format.js";

const COMPONENTS = ["tax season", "festivals", "price and GST", "competitors", "seasonality"];

export default function External({ query, meta }) {
  const items = COMPONENTS.map((c) => ({ key: c, name: c[0].toUpperCase() + c.slice(1) }));
  const single = (key, name) => [{ key, name, color: "var(--s1)" }];
  const one = (v) => v.toFixed(2);
  return (
    <Page title="External factors" intro="Demand drivers the model separates out so marketing is not credited for them.">
      <Load path={`external?${query}`}>
        {(d) => (
          <>
            <Card title="Policies per month attributed to non-marketing factors" note="Each panel uses the same scale. Above zero adds sales, below zero removes them. Incomplete first and last months are left out.">
              <Multiples items={items} data={pivot(wholeMonths(d.monthly, meta), "month", "component", "policies")} x="month" shared />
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
