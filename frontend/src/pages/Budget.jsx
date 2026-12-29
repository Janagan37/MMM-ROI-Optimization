import { useEffect, useState } from "react";
import { request } from "../api.js";
import { Card, Page, Table, Tiles } from "../components/ui.jsx";
import { usePreferences } from "./Account.jsx";
import { Lines, Pairs } from "../components/charts.jsx";
import { crore, dec, lakhToCrore, num, pct, signed } from "../format.js";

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

export default function Budget({ meta }) {
  const prefs = usePreferences();
  const [input, setInput] = useState({ budget_pct: 100, flex_pct: prefs.flex, margin: Number(prefs.margin) || meta.default_margin });
  const [plan, setPlan] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let live = true;
    const timer = setTimeout(() => {
      request("optimize", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(input) })
        .then((p) => live && (setPlan(p), setError(null)))
        .catch((e) => live && setError(e.message));
    }, 250);
    return () => { live = false; clearTimeout(timer); };
  }, [input]);

  const set = (key) => (e) => setInput((s) => ({ ...s, [key]: Number(e.target.value) }));
  return (
    <Page title="Budget optimization" intro="Moves money to the channels with the highest contribution on the next rupee, within your limits. National figures, per year.">
      <div className="filters sliders">
        <Slider label="Total budget vs today" shown={`${input.budget_pct}%`} value={input.budget_pct} min="70" max="130" step="1" onChange={set("budget_pct")} />
        <Slider label="Max change per channel" shown={`±${input.flex_pct}%`} value={input.flex_pct} min="0" max="100" step="5" onChange={set("flex_pct")} />
        <Slider label="Contribution margin (assumption)" shown={pct(input.margin)} value={input.margin} min="0.2" max="0.7" step="0.01" onChange={set("margin")} />
      </div>
      {error && <div className="error" role="alert">{error}</div>}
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
              { key: "reason", label: "Why", wide: true },
            ]} />
          </Card>
          <OwnPlan input={input} />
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
