import { Card, Load, Page, Table } from "../components/ui.jsx";
import { Bars, Multiples, Stack } from "../components/charts.jsx";
import { compact, dec, lakhToCrore, num, pct, rupees, groupData, groupSeries, wholeMonths } from "../format.js";

function responseCurves(curves, current) {
  return Array.from({ length: 21 }, (_, i) => {
    const share = i / 10;
    const row = { share: `${share * 100}%` };
    for (const c of curves) {
      row[c.channel_id] = c.beta * (1 - Math.exp(-(share * current[c.channel_id]) / (1 - c.decay) / c.half_sat));
    }
    return row;
  });
}

export default function Channels({ query, meta }) {
  const items = meta.channels.map((c) => ({ key: c.id, name: c.name }));
  return (
    <Page title="Marketing channels" intro="Spend and activity, then how each channel responds to more or less money.">
      <Load path={`channels?${query}`}>
        {(d) => (
          <>
            <Card title="Activity and funnel" note="Attributed policies are platform or last-touch claims. They are not proof that marketing caused the sale.">
              <Table rows={d.channels} columns={[
                { key: "name", label: "Channel" },
                { key: "spend_lakh", label: "Spend", num: true, format: lakhToCrore },
                { key: "impressions", label: "Impressions", num: true, format: (v) => (v ? compact(v) : "n/a") },
                { key: "clicks", label: "Clicks", num: true, format: (v) => (v ? compact(v) : "n/a") },
                { key: "reach", label: "Reach", num: true, format: (v) => (v ? compact(v) : "n/a") },
                { key: "ctr", label: "CTR", num: true, format: (v) => pct(v, 2) },
                { key: "leads", label: "Leads", num: true, format: num },
                { key: "applications", label: "Applications", num: true, format: num },
                { key: "attributed_policies", label: "Attributed", num: true, format: num },
                { key: "incremental_policies", label: "Incremental", num: true, format: num },
                { key: "attributed_cac", label: "Attributed CAC", num: true, format: rupees },
                { key: "incremental_cac", label: "Incremental CAC", num: true, format: rupees },
              ]} />
            </Card>
            <Card title="Monthly spend by channel group (₹ lakh)" note="Incomplete first and last months are left out. The table above lists every channel.">
              <Stack data={groupData(wholeMonths(d.monthly_spend, meta), "month", "channel_id", "spend_lakh")} x="month" series={groupSeries} />
            </Card>
            <Card title="Channel effectiveness score" note={`Weights: ${Object.entries(d.weights).map(([k, w]) => `${k.replaceAll("_", " ")} ${w * 100}%`).join(", ")}.`}>
              <Bars data={d.scores} label="name" value="score" name="Score (0-100)" />
              <Table fold rows={d.scores.map((s) => ({ ...s, ...s.components }))} columns={[
                { key: "name", label: "Channel" }, { key: "score", label: "Score", num: true },
                ...Object.keys(d.weights).map((k) => ({ key: k, label: k.replaceAll("_", " "), num: true, format: num })),
                { key: "reason", label: "Why", wide: true },
              ]} />
              <ul className="note">{Object.keys(d.weights).map((k) => <li key={k}><b>{k.replaceAll("_", " ")}</b>: {d.anchors[k]}</li>)}</ul>
            </Card>
            <Card title="Response curves: weekly incremental policies" note="Horizontal axis is weekly spend as a share of the last-52-week average (100% = today). Each chart has its own vertical scale. National, all filters ignored.">
              <Multiples items={items} data={responseCurves(d.curves, d.current_weekly_lakh)} x="share" mark={{ x: "100%", label: "today" }} />
              <Table fold rows={d.curves.map((c) => ({ ...c, name: meta.channels.find((m) => m.id === c.channel_id)?.name }))} columns={[
                { key: "name", label: "Channel" },
                { key: "decay", label: "Adstock decay", num: true, format: dec },
                { key: "half_sat", label: "Saturation scale (₹ lakh)", num: true, format: (v) => dec(v, 0) },
                { key: "beta", label: "Max weekly policies", num: true, format: num },
              ]} />
            </Card>
          </>
        )}
      </Load>
    </Page>
  );
}
