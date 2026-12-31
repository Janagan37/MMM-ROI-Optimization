import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { post } from "../api.js";
import { Card, Load, Page, Table } from "../components/ui.jsx";
import { day, num } from "../format.js";
import { usePreferences } from "./Account.jsx";

function Form({ fields, button, onSave }) {
  const [state, setState] = useState({ error: null, done: null });
  const submit = async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    try {
      await onSave(Object.fromEntries(new FormData(form)));
      form.reset();
      setState({ error: null, done: "Saved." });
    } catch (err) {
      setState({ error: err.message, done: null });
    }
  };
  return (
    <form className="sign" onSubmit={submit}>
      {fields}
      <div className="row"><button type="submit" className="primary">{button}</button></div>
      {state.error && <p className="error" role="alert">{state.error}</p>}
      <p className="note" role="status">{state.done}</p>
    </form>
  );
}

export default function Experiments({ meta }) {
  const [version, setVersion] = useState(0);
  const [params] = useSearchParams();
  const { name } = usePreferences();
  const reload = () => setVersion((v) => v + 1);
  const channel = (id) => meta.channels.find((c) => c.id === id)?.name ?? id;
  const region = (id) => meta.regions.find((r) => r.id === id)?.name ?? id;
  const options = (list) => list.map((o) => <option key={o.id} value={o.id}>{o.name}</option>);
  return (
    <Page title="Experiments" intro="Switch a channel off in one region, compare with the others, and record what happened. This is the strongest evidence available here.">
      <Card title="Plan a test" note="The smallest detectable loss comes from how much the region has moved against the others in the last half year. A channel expected to lose less than that needs a longer test.">
        <Form button="Save plan" onSave={async (f) => { await post("experiments", { ...f, weeks: Number(f.weeks) }); reload(); }} fields={(
          <>
            <label>Name<input name="name" required maxLength={80} /></label>
            <label>Channel<select name="channel_id" defaultValue={params.get("channel") ?? meta.channels[0].id}>{options(meta.channels)}</select></label>
            <label>Region<select name="region_id">{options(meta.regions)}</select></label>
            <label>Start<input type="date" name="start" required /></label>
            <label>Weeks<input type="number" name="weeks" min="2" max="26" defaultValue="6" required /></label>
            <label>Your name<input name="person" required maxLength={60} defaultValue={name} /></label>
          </>
        )} />
      </Card>
      <Load path="experiments" version={version}>
        {({ experiments }) => (
          <>
            <Card title="Planned and completed tests">
              <Table rows={experiments} columns={[
                { key: "name", label: "Test" }, { key: "status", label: "Status" },
                { key: "channel_id", label: "Channel", format: channel }, { key: "region_id", label: "Region", format: region },
                { key: "start", label: "Start", format: day }, { key: "weeks", label: "Weeks", num: true },
                { key: "model_weekly_loss", label: "Model expects to lose / week", num: true, format: num },
                { key: "detectable_weekly_loss", label: "Smallest detectable / week", num: true, format: num },
                { key: "measured_weekly_loss", label: "Measured / week", num: true, format: (v) => (v === undefined ? "Not yet" : num(v)) },
                { key: "verdict", label: "Result", format: (v) => v ?? "Not yet" },
                { key: "person", label: "Planned by" },
              ]} />
            </Card>
            {experiments.some((x) => x.status === "Planned") && (
              <Card title="Record a result" note="Enter the difference-in-differences estimate and its 95% range.">
                <Form button="Save result" onSave={async (f) => {
                  await post("experiments/result", Object.fromEntries(Object.entries(f).map(([k, v]) => [k, k === "person" ? v : Number(v)])));
                  reload();
                }} fields={(
                  <>
                    <label>Test<select name="id">{experiments.filter((x) => x.status === "Planned").map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select></label>
                    <label>Measured weekly loss<input type="number" step="any" name="measured_weekly_loss" required /></label>
                    <label>Range low<input type="number" step="any" name="ci_low" required /></label>
                    <label>Range high<input type="number" step="any" name="ci_high" required /></label>
                    <label>Your name<input name="person" required maxLength={60} defaultValue={name} /></label>
                  </>
                )} />
              </Card>
            )}
          </>
        )}
      </Load>
    </Page>
  );
}
