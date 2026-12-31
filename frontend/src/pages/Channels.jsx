import { useState } from "react";
import { Card, Load, Page, Table, Tiles } from "../components/ui.jsx";
import { Bars, Lines, Multiples, Stack } from "../components/charts.jsx";
import { compact, crore, dec, signed, lakhToCrore, num, pct, rupees, groupData, groupSeries, wholeMonths } from "../format.js";

// Offline channels have no clicks or platform attribution; say so rather than showing a zero.
const or = (label, format) => (v) => (v === null || v === undefined ? label : format(v));
const offline = (format) => or("Not applicable", format);
const collected = (format) => or("Not collected", format);

function Detail({ query, meta }) {
  const [chosen, setChosen] = useState(meta.channels[0]?.id);
  const params = new URLSearchParams(query);
  const channel = params.get("channel") ?? chosen;
  params.set("channel", channel);
  return (
    <Card title="One channel in detail">
      {!new URLSearchParams(query).get("channel") && (
        <label className="inline">Channel
          <select value={channel} onChange={(e) => setChosen(e.target.value)}>{meta.channels.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
        </label>
      )}
      <Load path={`channel?${params}`}>
        {(d) => {
          if (!d.summary) return <p className="empty">No data for this channel in the selection.</p>;
          const s = d.summary;
          return (
            <>
              <Tiles items={[
                ["ROMI", signed(s.romi), `likely ${signed(s.romi_low)} to ${signed(s.romi_high)}`],
                ["Next rupee", signed(s.marginal_romi), "return on a little more spend"],
                ["Contribution", crore(s.contribution), "model estimate"],
                ["Confidence", d.confidence, `${d.quality.weeks_with_spend} weeks of spend; ${d.quality.rows_without_reach} of ${num(d.quality.rows)} rows lack reach`],
              ]} />
              <p>Recommended action: <b>{d.action}</b></p>
              <h3>Weekly spend by month (₹ lakh)</h3>
              <Lines data={wholeMonths(d.monthly, meta)} x="month" series={[{ key: "spend_lakh", name: "Spend (₹ lakh)", color: "var(--s2)" }]} />
              <h3>Incremental policies by month</h3>
              <Lines data={wholeMonths(d.monthly, meta)} x="month" series={[{ key: "incremental_policies", name: "Incremental policies", color: "var(--s1)" }]} />
              <h3>By region</h3>
              <Table rows={d.regions} columns={[
                { key: "region", label: "Region" },
                { key: "spend_lakh", label: "Spend", num: true, format: lakhToCrore },
                { key: "incremental_policies", label: "Incremental", num: true, format: num },
                { key: "romi", label: "ROMI", num: true, format: signed },
              ]} />
            </>
          );
        }}
      </Load>
    </Card>
  );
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
                { key: "impressions", label: "Impressions", num: true, format: collected(compact) },
                { key: "clicks", label: "Clicks", num: true, format: offline(compact) },
                { key: "avg_weekly_reach", label: "Avg weekly reach", num: true, format: collected(compact) },
                { key: "ctr", label: "CTR", num: true, format: offline((v) => pct(v, 2)) },
                { key: "leads", label: "Leads", num: true, format: num },
                { key: "applications", label: "Applications", num: true, format: num },
                { key: "attributed_policies", label: "Attributed", num: true, format: offline(num) },
                { key: "incremental_policies", label: "Incremental", num: true, format: num },
                { key: "attributed_cac", label: "Attributed CAC", num: true, format: offline(rupees) },
                { key: "incremental_cac", label: "Incremental CAC", num: true, format: rupees },
              ]} />
            </Card>
            <Card title="Monthly spend by channel group (₹ lakh)" note="Incomplete first and last months are left out. The table above lists every channel.">
              <Stack data={groupData(wholeMonths(d.monthly_spend, meta), "month", "channel_id", "spend_lakh")} x="month" series={groupSeries} />
            </Card>
            <Detail query={query} meta={meta} />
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
              <Multiples items={items} data={d.curve_points.map((p) => ({ ...p, share: `${Math.round(p.share * 100)}%` }))} x="share" mark={{ x: "100%", label: "today" }} />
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
