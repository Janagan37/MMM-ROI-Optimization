import { useEffect, useMemo, useState } from "react";
import { request } from "../api.js";
import { Card, Loading, Page, Table, Tiles } from "../components/ui.jsx";
import { usePreferences } from "./Account.jsx";
import { Lines, Pairs } from "../components/charts.jsx";
import { crore, dec, lakhToCrore, num, pct, rupees, signed } from "../format.js";

function Slider({ label, value, shown, ...props }) {
  return (
    <label>{label}<b>{shown}</b><input type="range" value={value} aria-valuetext={shown} {...props} /></label>
  );
}

const VERDICTS = {
  better: (r) => `Your plan is expected to earn ${crore(r.net_difference)} a year more than the recommendation.`,
  worse: (r) => `Your plan is expected to earn ${crore(-r.net_difference)} a year less than the recommendation.`,
  "too close to call": () => "Too close to call: the model cannot separate your plan from the recommendation.",
  "not enough evidence": () => "Not enough evidence: some spend is outside anything in the past data.",
};

/** What makes the two plans unlike: without this, "earns more" can simply mean "spends more". */
function differences(r, flex) {
  const extra = r.yours.spend_lakh - r.recommended.spend_lakh;
  const beyond = r.channels.some((c) => c.current_weekly_lakh && Math.abs(c.your_weekly_lakh / c.current_weekly_lakh - 1) > flex / 100 + 0.001);
  return [
    Math.abs(extra) > 0.001 * r.recommended.spend_lakh && `Your plan spends ${lakhToCrore(Math.abs(extra))} ${extra > 0 ? "more" : "less"} a year in total.`,
    beyond && `It changes some channels by more than the ±${flex}% limit the recommendation keeps to.`,
  ].filter(Boolean).join(" ");
}

function likelyRange(r) {
  if (r.verdict === "better") return `Likely gain: ${crore(r.net_difference_low)} to ${crore(r.net_difference_high)}.`;
  if (r.verdict === "worse") return `Likely shortfall: ${crore(-r.net_difference_high)} to ${crore(-r.net_difference_low)}.`;
  return "";
}

/** The user's weekly spend per channel, judged by the same model as the recommendation. */
function OwnPlan({ input }) {
  const [typed, setTyped] = useState({});   // only channels the user changed; the rest stay at today's
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let live = true;
    const spend = Object.fromEntries(Object.entries(typed).filter(([, v]) => v !== "").map(([c, v]) => [c, Number(v)]));
    const timer = setTimeout(() => {
      request("compare-plan", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...input, spend }) })
        .then((r) => live && (setResult(r), setError(null)))
        .catch((e) => live && setError(typeof e.message === "string" ? e.message : "Could not compare this plan."));
    }, 400);
    return () => { live = false; clearTimeout(timer); };
  }, [typed, input]);

  const copy = (key) => setTyped(Object.fromEntries(result.channels.map((c) => [c.channel_id, c[key].toFixed(1)])));
  const metrics = result && [
    ["Yearly spend", "spend_lakh", lakhToCrore],
    ["Extra policies", "incremental_policies", num],
    ["Net contribution", "net", crore],
    ["ROMI", "romi", signed],
  ];
  return (
    <Card title="Try your own plan" note="Type a weekly spend in ₹ lakh. Channels you leave alone stay at today's spend. Nothing is saved.">
      {error && <div className="error" role="alert">{error}</div>}
      {result && (
        <>
          <div className="tableactions">
            <button type="button" onClick={() => setTyped({})}>Copy today</button>
            <button type="button" onClick={() => copy("recommended_weekly_lakh")}>Copy recommended</button>
          </div>
          <div className="flag" role="status">
            <b>{VERDICTS[result.verdict](result)}</b>{" "}
            {result.verdict === "worse" && `Most of the gap comes from ${result.biggest_gap}. `}
            {likelyRange(result)}{" "}
            {differences(result, Math.max(input.flex_pct, Math.abs(input.budget_pct - 100)))}{" "}
            {result.verdict !== "worse" && "Test it in a few regions before moving the budget."}
          </div>
          <Table rows={result.channels} columns={[
            { key: "name", label: "Channel" },
            { key: "current_weekly_lakh", label: "Today / week", num: true, format: (v) => dec(v, 1) },
            { key: "recommended_weekly_lakh", label: "Recommended / week", num: true, format: (v) => dec(v, 1) },
            { key: "your_weekly_lakh", label: "Your plan / week", num: true, sortable: false, format: (v, row) => (
              <>
                <input type="number" min="0" max="100000" step="1" aria-label={`Your weekly spend on ${row.name}, ₹ lakh`}
                  value={typed[row.channel_id] ?? row.current_weekly_lakh.toFixed(1)}
                  onChange={(e) => setTyped((t) => ({ ...t, [row.channel_id]: e.target.value }))} />
                {row.outside && <small> ⚠ past data: {dec(row.seen_min, 0)} to {dec(row.seen_max, 0)}</small>}
              </>
            ) },
          ]} />
          <Table sortable={false} rows={metrics.map(([label, key, format]) => ({
            label,
            today: format(result.current[key]),
            recommended: format(result.recommended[key]),
            yours: format(result.yours[key]),
          }))} columns={[
            { key: "label", label: "Per year" }, { key: "today", label: "Today", num: true },
            { key: "recommended", label: "Recommended", num: true }, { key: "yours", label: "Your plan", num: true },
          ]} />
          <p className="note">
            Your plan's extra policies: likely {num(result.yours.policies_low)} to {num(result.yours.policies_high)}.
            {result.best_for_your_budget && ` The best split of your own total (${lakhToCrore(result.best_for_your_budget.spend_lakh)}) would earn ${crore(result.best_for_your_budget.net - result.yours.net)} a year more than your split.`}
          </p>
        </>
      )}
    </Card>
  );
}

function Limits({ channels, limits, setLimits, protect, setProtect }) {
  const change = (id, key) => (e) => setLimits((all) => {
    const next = { ...all, [id]: { ...all[id], [key]: e.target.value } };
    if (!next[id].min && !next[id].max) delete next[id];
    return next;
  });
  return (
    <Card title="Channel limits" note="Weekly spend in ₹ lakh. Your minimum and maximum are never broken, even when the total budget changes. Leave a box empty for no limit.">
      <label className="check"><input type="checkbox" checked={protect} onChange={(e) => setProtect(e.target.checked)} />
        Move poorly measured channels by at most 10%</label>
      <details>
        <summary>Set a minimum or maximum per channel{Object.keys(limits).length > 0 && ` (${Object.keys(limits).length} set)`}</summary>
        <div className="limits">
          {channels.map((c) => (
            <fieldset key={c.id}>
              <legend>{c.name}</legend>
              <label>Min<input type="number" min="0" value={limits[c.id]?.min ?? ""} onChange={change(c.id, "min")} /></label>
              <label>Max<input type="number" min="0" value={limits[c.id]?.max ?? ""} onChange={change(c.id, "max")} /></label>
            </fieldset>
          ))}
        </div>
        <button type="button" onClick={() => setLimits({})}>Clear limits</button>
      </details>
    </Card>
  );
}

function Scenarios({ plan }) {
  const [pick, setPick] = useState("Balanced");
  const chosen = plan.planning.find((p) => p.name === pick) ?? plan.planning[0];
  if (!chosen) return <Card title="Planning scenarios"><p className="empty">Your channel limits rule out all three scenario budgets.</p></Card>;
  const rows = [
    ["Total yearly spend", (s) => lakhToCrore(s.spend_lakh)],
    ["Expected incremental policies", (s) => num(s.incremental_policies)],
    ["90% range", (s) => `${num(s.policies_low)} to ${num(s.policies_high)}`],
    ["Expected contribution", (s) => crore(s.contribution)],
    ["Net incremental contribution", (s) => crore(s.net)],
    ["ROMI", (s) => signed(s.romi)],
    ["Cost per incremental policy", (s) => rupees(s.incremental_cac)],
    ["Spend in poorly measured channels", (s) => pct(s.unsure_spend_share)],
  ];
  return (
    <Card title="Planning scenarios" note="Conservative: 90% of today's budget, ±10% per channel. Balanced: 100%, ±20%. Growth-focused: 115%, ±30%. Your channel limits apply to all three.">
      <Table sortable={false} rows={rows.map(([label, format]) => ({
        label, today: format({ ...plan.current, incremental_cac: plan.current.spend_lakh * 1e5 / plan.current.incremental_policies, unsure_spend_share: null }),
        ...Object.fromEntries(plan.planning.map((s) => [s.name, format(s)])),
      }))} columns={[{ key: "label", label: "Per year" }, { key: "today", label: "Today", num: true },
        ...plan.planning.map((s) => ({ key: s.name, label: s.name, num: true }))]} />
      <label className="inline">Allocation for
        <select value={chosen.name} onChange={(e) => setPick(e.target.value)}>{plan.planning.map((s) => <option key={s.name}>{s.name}</option>)}</select>
      </label>
      <Table rows={chosen.channels} columns={[
        { key: "name", label: "Channel" },
        { key: "current_weekly_lakh", label: "Today / week", num: true, format: (v) => dec(v, 1) },
        { key: "proposed_weekly_lakh", label: `${chosen.name} / week`, num: true, format: (v) => dec(v, 1) },
        { key: "change", label: "Change", num: true, format: signed },
      ]} />
    </Card>
  );
}

function Sensitivity({ rows }) {
  return (
    <Card title="If returns are higher or lower than estimated" note="The recommended allocation, with every channel's return scaled by the same amount. The last column compares it with today's allocation under the same assumption.">
      <Table sortable={false} rows={rows} columns={[
        { key: "returns", label: "Returns", format: (v) => (v ? signed(v) : "As estimated") },
        { key: "contribution", label: "Contribution", num: true, format: crore },
        { key: "net", label: "Net contribution", num: true, format: crore },
        { key: "romi", label: "ROMI", num: true, format: signed },
        { key: "gain_over_today", label: "Gain over today", num: true, format: crore },
      ]} />
    </Card>
  );
}

export default function Budget({ meta }) {
  const prefs = usePreferences();
  const [input, setInput] = useState({ budget_pct: 100, flex_pct: prefs.flex, margin: Number(prefs.margin) || meta.default_margin });
  const [plan, setPlan] = useState(null);
  const [error, setError] = useState(null);
  const [limits, setLimits] = useState({});
  const [protect, setProtect] = useState(true);
  const full = useMemo(() => ({
    ...input, protect_uncertain: protect,
    limits: Object.fromEntries(Object.entries(limits).map(([c, l]) => [c, Object.fromEntries(
      Object.entries(l).filter(([, v]) => v !== "" && v !== undefined).map(([k, v]) => [k, Number(v)]))])),
  }), [input, limits, protect]);

  useEffect(() => {
    let live = true;
    const timer = setTimeout(() => {
      request("optimize", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(full) })
        .then((p) => live && (setPlan(p), setError(null)))
        .catch((e) => live && setError(e.message));
    }, 250);
    return () => { live = false; clearTimeout(timer); };
  }, [full]);

  const set = (key) => (e) => setInput((s) => ({ ...s, [key]: Number(e.target.value) }));
  return (
    <Page title="Budget optimization" intro="Moves money to the channels with the highest contribution on the next rupee, within your limits. National figures, per year.">
      <div className="filters sliders">
        <Slider label="Total budget vs today" shown={`${input.budget_pct}%`} value={input.budget_pct} min="70" max="130" step="1" onChange={set("budget_pct")} />
        <Slider label="Max change per channel" shown={`±${input.flex_pct}%`} value={input.flex_pct} min="0" max="100" step="5" onChange={set("flex_pct")} />
        <Slider label="Contribution margin (assumption)" shown={pct(input.margin)} value={input.margin} min="0.2" max="0.7" step="0.01" onChange={set("margin")} />
      </div>
      <Limits channels={meta.channels} limits={limits} setLimits={setLimits} protect={protect} setProtect={setProtect} />
      {error && <div className="error" role="alert">{error}{plan && " The figures below are from the last plan that could be made."}</div>}
      {!plan && !error && <Loading />}
      {plan && (
        <>
          {plan.flex_pct > input.flex_pct && <p className="note">Channel limit widened to ±{dec(plan.flex_pct, 0)}% so the total budget can be reached.</p>}
          <Tiles items={[
            ["Yearly media budget", lakhToCrore(plan.recommended.spend_lakh), `today ${lakhToCrore(plan.current.spend_lakh)}`],
            ["Expected incremental policies", num(plan.recommended.incremental_policies), `90% range ${num(plan.recommended.policies_low)} to ${num(plan.recommended.policies_high)}`],
            ["Change in net contribution", crore(plan.recommended.net - plan.current.net), "against today's allocation"],
            ["ROMI", signed(plan.recommended.romi), `today ${signed(plan.current.romi)}`],
          ]} />
          {Math.max(...plan.channels.map((c) => c.marginal_romi_after)) < 0 && (
            <div className="flag" role="note">At this budget the last rupee in every channel returns less than it costs. The total is above the profit-maximising level; try a lower budget.</div>
          )}
          <Card title="Weekly spend: today and recommended (₹ lakh)">
            <Pairs data={plan.channels} x="name" format={(v) => dec(v, 1)} series={[
              { key: "current_weekly_lakh", name: "Today", color: "var(--s1)" },
              { key: "recommended_weekly_lakh", name: "Recommended", color: "var(--s2)" },
            ]} />
            <Table rows={plan.channels} columns={[
              { key: "name", label: "Channel" }, { key: "action", label: "Action" },
              { key: "current_weekly_lakh", label: "Today / week", num: true, format: (v) => dec(v, 1) },
              { key: "recommended_weekly_lakh", label: "Recommended / week", num: true, format: (v) => dec(v, 1) },
              { key: "change", label: "Change", num: true, format: signed },
              { key: "confidence", label: "Confidence" },
              { key: "reason", label: "Why", wide: true },
            ]} />
          </Card>
          <Scenarios plan={plan} />
          <Sensitivity rows={plan.sensitivity} />
          <OwnPlan input={full} />
          <Card title="Budget scenarios: expected incremental policies per year" note="Each scenario is optimised within the channel limit. Ranges reflect model uncertainty only, not market change.">
            <Lines data={plan.scenarios.map((s) => ({ ...s, budget: `${s.budget_pct}%` }))} x="budget" series={[
              { key: "incremental_policies", name: "Expected", color: "var(--s1)" },
              { key: "policies_low", name: "Low", color: "var(--s2)", dashed: true },
              { key: "policies_high", name: "High", color: "var(--s3)", dashed: true },
            ]} />
            <Table fold rows={plan.scenarios} columns={[
              { key: "budget_pct", label: "Budget", format: (v) => `${v}%` },
              { key: "spend_lakh", label: "Yearly spend", num: true, format: lakhToCrore },
              { key: "incremental_policies", label: "Incremental policies", num: true, format: num },
              { key: "net", label: "Net contribution", num: true, format: crore },
              { key: "romi", label: "ROMI", num: true, format: signed },
            ]} />
          </Card>
        </>
      )}
    </Page>
  );
}
