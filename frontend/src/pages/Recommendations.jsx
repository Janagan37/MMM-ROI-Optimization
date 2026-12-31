import { useState } from "react";
import { Link } from "react-router-dom";
import { post, useApi } from "../api.js";
import { Card, Load, Page, SignForm } from "../components/ui.jsx";
import { crore, day, dec, num, signed } from "../format.js";

const DONE = { approve: "Approved", reject: "Rejected", review: "Saved for review", comment: "Commented on" };

function Numbers({ item }) {
  if (item.current_weekly_lakh === undefined) return null;
  return (
    <dl className="facts">
      <div><dt>Weekly spend</dt><dd>₹{dec(item.current_weekly_lakh, 1)} lakh → ₹{dec(item.proposed_weekly_lakh, 1)} lakh</dd></div>
      <div><dt>Incremental policies a year</dt><dd>{item.policies_change >= 0 ? "+" : "−"}{num(Math.abs(item.policies_change))}</dd></div>
      <div><dt>Contribution a year</dt><dd>{item.contribution_change >= 0 ? "+" : "−"}{crore(Math.abs(item.contribution_change))}</dd></div>
      <div><dt>Channel ROMI</dt><dd>{signed(item.romi_now)} → {signed(item.romi_after)}</dd></div>
    </dl>
  );
}

export default function Recommendations() {
  const [version, setVersion] = useState(0);
  const history = useApi("decisions", version);
  const decisions = history.data?.decisions ?? [];
  const save = (key) => async (action, who) => {
    await post("decisions", { key, action, ...who });
    setVersion((v) => v + 1);
  };
  return (
    <Page title="Business recommendations" intro="Generated from the current model run at today's total budget with a ±30% channel limit. A person decides; nothing is moved automatically.">
      <Load path="recommendations">
        {(d) => (
          <>
            <p className="note">{d.caveat} Estimated yearly net contribution gain: <b>{crore(d.yearly_net_gain)}</b>.</p>
            {history.error && <p className="error" role="alert">Decisions could not be loaded: {history.error}</p>}
            <div className="grid">
              {d.items.map((item) => {
                const mine = decisions.filter((x) => x.key === item.key);
                const latest = mine.find((x) => x.action !== "comment");
                return (
                  <Card key={item.key} title={item.title}>
                    <p>{item.why}</p>
                    <Numbers item={item} />
                    <p><span className={`badge ${item.confidence}`}>{item.confidence} confidence</span>
                      {latest && <span className={`badge ${latest.action}`}>{DONE[latest.action]} by {latest.name}</span>}</p>
                    <p className="note">Next step: {item.next_step}</p>
                    <details>
                      <summary>View evidence and risks</summary>
                      <ul>{item.evidence.map((e) => <li key={e}>{e}</li>)}</ul>
                      <p><b>Risks</b></p>
                      <ul>{item.risks.map((e) => <li key={e}>{e}</li>)}</ul>
                      <p className="row">
                        <Link to="/budget">Compare scenarios</Link>
                        {item.current_weekly_lakh !== undefined && <Link to={`/experiments?channel=${item.key}`}>Plan an experiment</Link>}
                      </p>
                    </details>
                    <details>
                      <summary>Decide or comment{mine.length > 0 && ` (${mine.length})`}</summary>
                      <SignForm onSave={save(item.key)} actions={[["approve", "Approve"], ["reject", "Reject"], ["review", "Save for review"], ["comment", "Comment"]]} />
                      <ul className="history">
                        {mine.map((x) => <li key={x.id}><b>{DONE[x.action]}</b> by {x.name}{!x.verified && " (name not verified)"}, {day(x.at)}, model run {x.run_id}{x.comment && `: ${x.comment}`}</li>)}
                      </ul>
                    </details>
                  </Card>
                );
              })}
            </div>
          </>
        )}
      </Load>
    </Page>
  );
}
