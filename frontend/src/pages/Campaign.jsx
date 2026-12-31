import { useState } from "react";
import { Link } from "react-router-dom";
import { post, useApi } from "../api.js";
import { Bars, Lines } from "../components/charts.jsx";
import { Card, Load, Page, Table, Tiles } from "../components/ui.jsx";
import { day, money, num, pct, signed } from "../format.js";

const BASIS = { recorded: "high", "model estimate": "medium", "general advice": "not-assessed" };

function Summary({ body, enabled }) {
  const [state, setState] = useState({ text: null, source: null, error: null, busy: false });
  const write = async () => {
    setState({ text: null, error: null, busy: true });
    try {
      const d = await post("campaign/summary", body);
      setState({ text: d.text, source: d.source, error: null, busy: false });
    } catch (e) {
      setState({ text: null, error: e.message, busy: false });
    }
  };
  return (
    <Card title="Written summary" note={enabled
      ? "Written by AI. Sends the figures on this page and your note to Anthropic, and is billed to the server's account. Check it against the figures before using it."
      : "The AI is not switched on yet, so this is a stand-in in fixed wording around the figures on this page. It does not read your note and nothing is sent anywhere."}>
      <button type="button" className="primary" disabled={state.busy} onClick={write}>{state.busy ? "Writing…" : "Write a summary and message ideas"}</button>
      {state.error && <p className="error" role="alert">{state.error}</p>}
      {state.text && (
        <>
          <p><span className={`badge ${state.source === "ai" ? "medium" : "not-assessed"}`}>{state.source === "ai" ? "written by AI" : "stand-in, not AI"}</span></p>
          <p className="written">{state.text}</p>
        </>
      )}
    </Card>
  );
}

function Result({ d, body, ai }) {
  const h = d.history, t = d.timing, e = d.expected;
  return (
    <>
      <p className="note">Plan for <b>{d.product.name}</b>, {d.region ?? "all regions"}, {money(d.budget.total_lakh * 1e5)} over {d.weeks} weeks. Data to {day(d.data_through)}.</p>
      <Tiles items={[
        ["Best time to start", day(t.windows[0].start), `${signed(t.windows[0].against_average)} demand against average`],
        ["Extra policies", num(e.incremental_policies), `likely ${num(e.policies_low)} to ${num(e.policies_high)}`],
        ["First-year contribution", money(e.contribution), "model estimate"],
        ["After media cost", money(e.net), e.net < 0 ? "does not pay back in year one" : "pays back in year one"],
      ]} />
      <Card title="Suggestions">
        <ul className="suggestions">
          {d.suggestions.map((s) => <li key={s.text}><span className={`badge ${BASIS[s.basis]}`}>{s.basis}</span> {s.text}</li>)}
        </ul>
        <p className="row"><Link to="/experiments">Plan a test</Link><Link to="/budget">Open budget planner</Link></p>
      </Card>
      <Card title="When to run it" note={`Forecast by ${t.method === "regression" ? "a regression on trend, season and calendar" : "repeating last year"}. Average error on the last 26 weeks: ${pct(t.test_error, 1)}; repeating last year: ${pct(t.last_year_error, 1)}.`}>
        <Lines data={t.weekly} x="week" series={[{ key: "policies", name: "Forecast policies a week", color: "var(--s1)" }]} />
        <Table sortable={false} rows={t.windows} columns={[
          { key: "start", label: "From", format: day }, { key: "end", label: "To", format: day },
          { key: "policies", label: "Forecast policies", num: true, format: num },
          { key: "against_average", label: "Against average", num: true, format: signed },
        ]} />
      </Card>
      <Card title="Where" note="Forecast is for the best weeks above. Past ROMI is this product's share of the model's channel effect.">
        <Bars data={d.regions} label="region" value="window_policies" name="Forecast policies in the best weeks" />
        <Table rows={d.regions} columns={[
          { key: "region", label: "Region" },
          { key: "window_policies", label: "Forecast", num: true, format: num },
          { key: "policies_52w", label: "Sold, last year", num: true, format: num },
          { key: "growth", label: "Growth", num: true, format: signed },
          { key: "past_romi", label: "Past ROMI", num: true, format: signed },
        ]} />
      </Card>
      <Card title="How to split the budget" note="Extra money on top of usual spend, placed where the next rupee earns most. No channel is pushed past double its usual spend; poorly measured ones by 10% at most.">
        <Table rows={d.budget.channels} columns={[
          { key: "name", label: "Channel" },
          { key: "extra_lakh", label: "Campaign (₹ lakh)", num: true, format: num },
          { key: "usual_weekly_lakh", label: "Usual a week", num: true, format: num },
          { key: "weekly_lakh", label: "During campaign", num: true, format: num },
          { key: "confidence", label: "Confidence" },
        ]} />
      </Card>
      <Card title="This product so far">
        <Tiles items={[
          ["Policies, last year", num(h.policies_52w), `${signed(h.growth)} on the year before`],
          ["Premium, last year", money(h.premium_52w)],
          ["Media spend, last year", money(h.spend_lakh_52w * 1e5)],
        ]} />
        <Lines data={h.monthly} x="month" series={[{ key: "policies", name: "Policies a month", color: "var(--s2)" }]} />
        <Table rows={h.channels} columns={[
          { key: "name", label: "Channel used" },
          { key: "spend_lakh", label: "Spend (₹ lakh)", num: true, format: num },
          { key: "attributed_policies", label: "Platform-reported policies", num: true, format: (v) => (v === null ? "Not collected" : num(v)) },
        ]} />
      </Card>
      <Card title="What competitors publicise" note="Public items only, not matched to your product. Their spend and timing are not public and are not estimated.">
        <Table search rows={d.competitors} columns={[
          { key: "insurer", label: "Insurer" }, { key: "product", label: "Product" }, { key: "topic", label: "Topic" },
          { key: "detail", label: "What they say", wide: true }, { key: "status", label: "Status" },
        ]} />
      </Card>
      <Summary body={body} enabled={ai} />
      <Card title="Read before using">
        <ul>{d.caveats.map((c) => <li key={c}>{c}</li>)}</ul>
      </Card>
    </>
  );
}

function Planner({ meta, ai }) {
  const [form, setForm] = useState({ note: "", product_id: ai.products[0].id, region_id: "", budget_lakh: "100", weeks: "6" });
  const [state, setState] = useState({ data: null, body: null, error: null, busy: false });
  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));
  const describe = (e) => {
    const note = e.target.value;
    const named = ai.products.find((p) => note.toLowerCase().includes(p.name.toLowerCase()));
    setForm((f) => ({ ...f, note, ...(named && { product_id: named.id }) }));
  };
  const submit = async (e) => {
    e.preventDefault();
    const body = { product_id: form.product_id, region_id: form.region_id || null, budget_lakh: Number(form.budget_lakh), weeks: Number(form.weeks), note: form.note };
    setState((s) => ({ ...s, error: null, busy: true }));
    try {
      setState({ data: await post("campaign", body), body, error: null, busy: false });
    } catch (err) {
      setState({ data: null, body: null, error: err.message, busy: false });
    }
  };
  return (
    <>
      <Card title="What are you promoting?">
        <form className="sign" onSubmit={submit}>
          <label className="full">In your own words (optional)<input value={form.note} maxLength={1000} placeholder="I am going to promote Young Star to first-time buyers" onChange={describe} /></label>
          <label>Product<select value={form.product_id} onChange={set("product_id")}>{ai.products.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
          <label>Region<select value={form.region_id} onChange={set("region_id")}><option value="">All regions</option>{meta.regions.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}</select></label>
          <label>Budget, ₹ lakh<input type="number" min="1" step="any" required value={form.budget_lakh} onChange={set("budget_lakh")} /></label>
          <label>Weeks<input type="number" min="1" max="26" required value={form.weeks} onChange={set("weeks")} /></label>
          <div className="row"><button type="submit" className="primary" disabled={state.busy}>{state.busy ? "Working…" : "Make the plan"}</button></div>
        </form>
      </Card>
      {state.error && <div className="error" role="alert">{state.error}</div>}
      {state.data && <Result d={state.data} body={state.body} ai={ai.enabled} />}
    </>
  );
}

export default function Campaign({ meta }) {
  return (
    <Page title="Campaign planner" intro="Tell it what you want to promote. It shows the record so far, when and where demand is forecast to be high, how to split the money and what to watch.">
      <Load path="campaign/ai">{(ai) => <Planner meta={meta} ai={ai} />}</Load>
    </Page>
  );
}
