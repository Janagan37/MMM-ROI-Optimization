import { useState } from "react";
import { Card, Load, Page, Table } from "../components/ui.jsx";
import { Lines, Multiples } from "../components/charts.jsx";
import { dec, num, pivot, signed, wholeMonths } from "../format.js";

const COMPONENTS = ["tax season", "festivals", "price and GST", "competitors", "seasonality"];

/** The season's average week against an ordinary one, in words. */
function compare(row, other, name) {
  const change = (key) => (other[key] ? signed(row[key] / other[key] - 1) : "n/a");
  const rate = (v) => (v === null ? "none" : num(v));
  return `${row.season}: ${name} sold ${num(row.policies)} policies a week (${change("policies")} against other weeks) `
    + `on ${change("spend_lakh")} spend. Each ₹1 lakh went with ${rate(row.extra_per_lakh)} extra policies, against ${rate(other.extra_per_lakh)}.`;
}

/** How one policy did when it was advertised in each season. */
export function SeasonReport({ query, products, product: fixed }) {
  const [chosen, setProduct] = useState(products[0]?.id);
  const product = fixed ?? chosen;
  const name = products.find((p) => p.id === product)?.name ?? product;
  return (
    <Card title={fixed ? "By season" : "How each policy did by season"} note="Sales and spend are as recorded, per average week; a higher figure in a season does not prove the season or the advertising caused it. Extra policies are the model's estimate for each channel, shared among policies by spend, so the model cannot yet say one policy responds to advertising better than another. They include carry-over from earlier weeks.">
      {!fixed && (
        <label className="inline">Policy
          <select value={product} onChange={(e) => setProduct(e.target.value)}>
            {products.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        </label>
      )}
      <Load path={`season-report?${query}${query ? "&" : ""}product=${product}`}>
        {({ seasons }) => {
          const other = seasons.find((r) => r.season === "Other weeks");
          return (
            <>
              {other && <ul>{seasons.filter((r) => r !== other).map((r) => <li key={r.season}>{compare(r, other, name)}</li>)}</ul>}
              <Table rows={seasons} columns={[
                { key: "season", label: "Season" },
                { key: "weeks", label: "Weeks", num: true },
                { key: "spend_lakh", label: "Spend / week (₹ lakh)", num: true, format: (v) => dec(v, 1) },
                { key: "policies", label: "Policies sold / week", num: true, format: num },
                { key: "extra_policies", label: "Extra from marketing / week", num: true, format: num },
                { key: "extra_per_lakh", label: "Extra per ₹1 lakh", num: true, format: num },
              ]} />
            </>
          );
        }}
      </Load>
    </Card>
  );
}

function FactorTrend({ factors, monthly }) {
  const [component, setComponent] = useState(factors[0]?.component);
  const chosen = factors.find((f) => f.component === component) ?? factors[0];
  return (
    <Card title="One factor over time" note="Policies a month the model attributes to this factor. An association in past data is not proof that the factor caused them.">
      <label className="inline">Factor
        <select value={component} onChange={(e) => setComponent(e.target.value)}>{factors.map((f) => <option key={f.component} value={f.component}>{f.factor}</option>)}</select>
      </label>
      <p className="note">{chosen.note} Source: {chosen.source}.</p>
      <Lines data={pivot(monthly, "month", "component", "policies")} x="month" series={[{ key: component, name: chosen.factor, color: "var(--s1)" }]} />
    </Card>
  );
}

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
            <SeasonReport query={query} products={meta.products} />
            <Card title="Estimated influence">
              <Table rows={d.factors} columns={[
                { key: "factor", label: "Factor" }, { key: "weekly_policies", label: "Policies per week", num: true, format: num }, { key: "note", label: "Reading", wide: true },
                { key: "source", label: "Source", text: true }, { key: "from", label: "Data from" }, { key: "to", label: "Data to" },
                { key: "availability", label: "Availability" }, { key: "confidence", label: "Confidence", text: true },
              ]} />
            </Card>
            <FactorTrend factors={d.factors} monthly={wholeMonths(d.monthly, meta)} />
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
