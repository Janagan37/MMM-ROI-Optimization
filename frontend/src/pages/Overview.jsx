import { Card, Load, Page, Table, Tiles } from "../components/ui.jsx";
import { Bars, Lines } from "../components/charts.jsx";
import { crore, day, num, rupees, signed, wholeMonths } from "../format.js";

/** "Up 5% on the earlier period", in words as well as colour. `good` is the direction that helps. */
function Change({ value, points, good }) {
  if (value === null || value === undefined) return <span className="change">No earlier figure</span>;
  const size = Math.round(value * 100);
  if (!size) return <span className="change">No change</span>;
  const tone = good ? (Math.sign(size) === good ? "better" : "worse") : "";
  return <span className={`change ${tone}`}>{size > 0 ? "▲ Up" : "▼ Down"} {Math.abs(size)}{points ? " points" : "%"}</span>;
}

const show = (format, v) => (v === null || v === undefined ? "No data" : format(v));

function compared(c) {
  if (!c) return "There is no earlier period of the same length to compare with.";
  const span = (p) => `${day(p.from)} to ${day(p.to)}`;
  return c.basis === "selection"
    ? `Changes compare ${span(c.period)} with ${span(c.earlier)}.`
    : `Figures cover the whole selection. Changes compare its last 52 weeks (${span(c.period)}) with the 52 before.`;
}

export default function Overview({ query, meta }) {
  const m = meta.metrics;
  return (
    <Page title="Executive overview" intro="What was sold, what marketing added on top of baseline demand, and what it returned.">
      <Load path={`overview?${query}`}>
        {({ kpis, comparison, insights, monthly, drivers }) => {
          if (kpis.policies === null) {
            return <p className="empty">No data for this selection. Try a wider period, or clear a filter.</p>;
          }
          const bars = Object.entries(drivers).filter(([k]) => k !== "unexplained")
            .map(([name, v]) => ({ name, policies: v })).sort((a, b) => b.policies - a.policies);
          const tile = (key, format, good, hint) => ({
            label: m[key].label, value: show(format, kpis[key]), about: m[key], hint,
            change: comparison && <Change value={comparison.change[key]} good={good} points={key === "romi"} />,
          });
          return (
            <>
              <Tiles items={[
                tile("policies", num, 1),
                tile("incremental_policies", num, 1),
                tile("media_spend", crore, 0, `Commission ${show(crore, kpis.commission)}, reported separately`),
                tile("incremental_contribution", crore, 1),
                tile("romi", signed, 1),
                tile("incremental_cac", rupees, -1),
              ]} />
              <p className="note period">{compared(comparison)}</p>
              {insights.length > 0 && (
                <Card title="What changed?" note="Written from the figures on this dashboard. Model estimates are not proof of cause.">
                  <ul className="insights">
                    {insights.map((i) => (
                      <li key={i.text} className={`is-${i.kind}`}>
                        <span className="tag">{i.kind === "warning" ? "⚠ Caution" : i.evidence}</span>
                        {i.text}
                      </li>
                    ))}
                  </ul>
                </Card>
              )}
              <div className="grid">
              <Card title="New policies by month" note="Recorded sales. Incomplete first and last months are left out.">
                <Lines height={360} data={wholeMonths(monthly, meta)} x="month" series={[{ key: "policies_issued", name: "Policies issued", color: "var(--s1)" }]} />
              </Card>
              <Card title="Average weekly policies by driver" note="Model estimate. Date and region filters apply to this chart. Negative bars pull sales down.">
                <Bars data={bars} label="name" value="policies" name="Policies per week" />
                <Table fold columns={[{ key: "name", label: "Driver" }, { key: "policies", label: "Policies per week", num: true, format: num }]} rows={bars} />
              </Card>
              </div>
            </>
          );
        }}
      </Load>
    </Page>
  );
}
