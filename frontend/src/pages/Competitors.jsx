import { useState } from "react";
import { post } from "../api.js";
import { Card, Load, Page, SignForm, Table } from "../components/ui.jsx";
import { day } from "../format.js";

const BADGE = { Verified: "high", "Needs review": "medium", Unavailable: "not-assessed" };
const FILTERS = [["insurer", "Insurer"], ["product", "Product"], ["topic", "Activity type"], ["status", "Status"]];

function Register({ facts, reload }) {
  const [chosen, setChosen] = useState({});
  const [since, setSince] = useState("");
  const [key, setKey] = useState("");
  const shown = facts.filter((f) => FILTERS.every(([k]) => !chosen[k] || f[k] === chosen[k]) && (!since || (f.discovered ?? "") >= since));
  const dates = [...new Set(shown.map((f) => f.discovered))].sort((a, b) => (b ?? "").localeCompare(a ?? ""));   // undated last
  const save = async (status, who) => {
    await post("reviews", { key, status, ...who });
    reload();
  };
  return (
    <>
      <div className="filters">
        {FILTERS.map(([k, label]) => (
          <label key={k}>{label}
            <select value={chosen[k] ?? ""} onChange={(e) => setChosen((c) => ({ ...c, [k]: e.target.value }))}>
              <option value="">All</option>
              {[...new Set(facts.map((f) => f[k]).filter(Boolean))].map((v) => <option key={v}>{v}</option>)}
            </select>
          </label>
        ))}
        <label>Discovered since<input type="date" value={since} onChange={(e) => setSince(e.target.value)} /></label>
      </div>
      <Card title="Activity timeline" note="Grouped by the date each item was found. Publication dates were not recorded with the sources, so none is shown.">
        {!shown.length && <p className="empty">Nothing matches these filters.</p>}
        <ol className="timeline">
          {dates.map((d) => (
            <li key={String(d)}>
              <h3>{d ? `Found ${day(d)}` : "Not found publicly"}</h3>
              <ul>
                {shown.filter((f) => f.discovered === d).map((f) => (
                  <li key={f.key}>
                    <p><b>{f.insurer}</b> · {[f.product, f.topic].filter(Boolean).join(" · ")} <span className={`badge ${BADGE[f.status]}`}>{f.status}</span></p>
                    <p>{f.detail}</p>
                    <p className="note">
                      {f.source_url?.startsWith("https://") ? <a href={f.source_url} target="_blank" rel="noreferrer">Open source</a> : "No source link"}
                      {f.reviewer && ` · Reviewed by ${f.reviewer}, ${day(f.reviewed_at)}${f.review_note ? `: ${f.review_note}` : ""}`}
                    </p>
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ol>
      </Card>
      <Card title="Review an item" note="Potential business impact belongs in the note, written by the reviewer. The app does not estimate competitor spend, reach or effect.">
        <label className="inline">Item
          <select value={key} onChange={(e) => setKey(e.target.value)}>
            <option value="">Choose one</option>
            {shown.map((f) => <option key={f.key} value={f.key}>{f.insurer}: {[f.product, f.topic].filter(Boolean).join(" – ")}</option>)}
          </select>
        </label>
        {key && <SignForm key={key} label="Note, including likely business impact" onSave={save}
          actions={[["Verified", "Mark verified"], ["Needs review", "Needs review"], ["Unavailable", "Unavailable"]]} />}
      </Card>
      <Card title="Full register">
        <Table search rows={shown} columns={[
          { key: "insurer", label: "Insurer" }, { key: "product", label: "Product" }, { key: "topic", label: "Topic" },
          { key: "detail", label: "Detail", wide: true }, { key: "status", label: "Status" }, { key: "discovered", label: "Discovered" },
          { key: "verification", label: "Source note" }, { key: "source_url", label: "Source link" },
        ]} />
      </Card>
    </>
  );
}

export default function Competitors() {
  const [version, setVersion] = useState(0);
  return (
    <Page title="Competitor intelligence" intro="Public information only, with its source. Anything not publicly available is marked, never estimated.">
      <Load path="competitors" version={version}>
        {({ facts }) => <Register facts={facts} reload={() => setVersion((v) => v + 1)} />}
      </Load>
    </Page>
  );
}
