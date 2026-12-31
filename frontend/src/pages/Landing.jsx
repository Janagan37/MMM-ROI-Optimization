import { useState } from "react";
import { Link } from "react-router-dom";
import { useApi } from "../api.js";
import { useSeen, useTween } from "../motion.js";
import { crore, num, pct, signed } from "../format.js";
import "../landing.css";
import ThemeButton from "../components/ThemeButton.jsx";

const W = 600, H = 300, MAX_SHARE = 2;

/** Reads the API's response curve at any spend share, joining its points with straight lines. */
function at(points, id, share) {
  const i = Math.min(points.length - 2, Math.max(0, points.findIndex((p) => p.share >= share) - 1));
  const [a, b] = [points[i], points[i + 1]];
  return a[id] + (b[id] - a[id]) * ((share - a.share) / (b.share - a.share));
}

function CurveDemo({ data }) {
  const [id, setId] = useState("tv");
  const [percent, setPercent] = useState(100);
  const channel = data.curves.some((c) => c.channel_id === id) ? id : data.curves[0].channel_id;
  const points = data.curve_points;
  const today = data.current_weekly_lakh[channel];
  const share = useTween(percent / 100);
  const top = points.at(-1)[channel] || 1;
  const x = (s) => (s / MAX_SHARE) * W;
  const y = (v) => H - 8 - (v / top) * (H - 24);
  const line = points.map((p, i) => `${i ? "L" : "M"}${x(p.share).toFixed(1)} ${y(p[channel]).toFixed(1)}`).join("");
  const now = at(points, channel, share);
  const added = at(points, channel, percent / 100);
  const difference = added - at(points, channel, 1);
  const name = data.channels.find((c) => c.channel_id === channel)?.name;

  return (
    <div className="demo">
      <div className="chips" role="group" aria-label="Channel">
        {data.channels.map((c) => (
          <button type="button" key={c.channel_id} aria-pressed={c.channel_id === channel}
            onClick={() => setId(c.channel_id)}>{c.name}</button>
        ))}
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Policies per week against ${name} spend`}>
        <line className="base" x1="0" y1={H - 8} x2={W} y2={H - 8} />
        <line className="today" x1={x(1)} y1="8" x2={x(1)} y2={H - 8} />
        <text x={x(1) + 8} y="18">today</text>
        <path className="area" d={`${line}L${W} ${H - 8}L0 ${H - 8}Z`} />
        <path key={channel} className="curve" pathLength="1" d={line} />
        <circle cx={x(share)} cy={y(now)} r="9" />
      </svg>
      <label className="drag">
        <span>Weekly {name} spend: <b>{percent}% of today</b> (₹ {(today * percent / 100).toFixed(1)} lakh)</span>
        <input type="range" min="0" max="200" step="5" value={percent} onChange={(e) => setPercent(Number(e.target.value))} />
      </label>
      <p className="outcome" aria-live="polite">
        <strong>{num(added)}</strong> extra policies a week.{" "}
        {percent === 100 ? "Move the slider to change the spend."
          : <><b>{difference >= 0 ? "+" : "−"}{num(Math.abs(difference))}</b> compared with today.</>}
      </p>
    </div>
  );
}

function Reveal({ children, className = "", ...rest }) {
  const [ref, seen] = useSeen();
  return <section ref={ref} className={`band ${seen ? "seen" : ""} ${className}`} {...rest}>{children}</section>;
}

/** rows: [{name, value, text}]. Bars grow when the section arrives. */
function BarList({ rows }) {
  const max = Math.max(...rows.map((r) => Math.abs(r.value)), 1);
  return (
    <ol className="barlist">
      {rows.map((r, i) => (
        <li key={r.name} style={{ "--share": Math.abs(r.value) / max, "--i": i }}>
          <span>{r.name}</span><i /><b>{r.text}</b>
        </li>
      ))}
    </ol>
  );
}

const PLACES = [
  ["/overview", "Executive overview", "Sales, spend and return at a glance."],
  ["/channels", "Marketing channels", "What each channel costs and how it responds."],
  ["/budget", "Budget optimization", "Try a different total and see where money moves."],
  ["/recommendations", "Recommendations", "What to change, and how sure the model is."],
  ["/competitors", "Competitor intelligence", "Public facts about other insurers, with sources."],
  ["/validation", "Model validation", "How far to trust the numbers."],
];

export default function Landing() {
  const channels = useApi("channels");
  const overview = useApi("overview");
  const model = useApi("model");
  const advice = useApi("recommendations");
  const error = channels.error || overview.error || model.error || advice.error;
  const report = model.data?.report;
  const names = model.data?.channels ?? {};

  return (
    <div className="landing">
      <header>
        <b>Marketing ROI and Budget Planner</b>
        <span className="sample">Synthetic data, not Star Health figures</span>
        <ThemeButton />
        <Link className="button" to="/overview">Open dashboard</Link>
      </header>

      <main>
        <section className="hero">
          <div>
            <h1>Understand what your marketing money brings back</h1>
            <ul className="benefits">
              <li>See which channels bring policies you would not have sold anyway.</li>
              <li>Find where the next rupee can earn more.</li>
              <li>Compare and test budget changes before committing money.</li>
            </ul>
            <p className="actions">
              <Link className="button" to="/overview">Open dashboard</Link>
              <Link to="/budget">Try a budget</Link>
            </p>
          </div>
          {channels.data ? <CurveDemo data={channels.data} />
            : <div className="demo waiting">{error ? "" : "Loading the model…"}</div>}
        </section>

        {error && <div className="error" role="alert">{error}</div>}

        {overview.data && (
          <Reveal className="totals">
            <h2>Marketing adds sales on top of normal demand</h2>
            <dl>
              <div><dt>Policies added by marketing</dt><dd>{num(overview.data.kpis.incremental_policies)}</dd></div>
              <div><dt>Media spend behind them</dt><dd>{crore(overview.data.kpis.media_spend)}</dd></div>
              <div><dt>Return on marketing spend</dt><dd>{signed(overview.data.kpis.romi)}</dd></div>
            </dl>
            <p className="note">All dates and regions. Modelled from synthetic data.</p>
          </Reveal>
        )}

        {channels.data && (
          <Reveal>
            <h2>A few channels do most of the work</h2>
            <p>Estimated policies each channel added.</p>
            <BarList rows={[...channels.data.channels].sort((a, b) => b.incremental_policies - a.incremental_policies)
              .map((c) => ({ name: c.name, value: c.incremental_policies, text: num(c.incremental_policies) }))} />
          </Reveal>
        )}

        {advice.data && (
          <Reveal>
            <h2>The same budget could earn more</h2>
            <p>Moving money between channels is estimated to add <b>{crore(advice.data.yearly_net_gain)}</b> a year after costs, with no channel changing by more than 30%.</p>
            <ul className="advice">
              {advice.data.items.slice(0, 4).map((a) => (
                <li key={a.title}><b>{a.title}</b><span>{a.confidence} confidence</span></li>
              ))}
            </ul>
            <p><Link to="/recommendations">Read all recommendations</Link></p>
          </Reveal>
        )}

        {report && (
          <Reveal>
            <h2>Checked against switching ads off</h2>
            <p>In each test, one channel was paused in one region. The model should expect a loss close to the measured one.</p>
            <div className="scroll">
              <table>
                <thead><tr><th>Test</th><th className="r">Measured weekly loss</th><th className="r">Model expected</th><th>Agreement</th></tr></thead>
                <tbody>
                  {report.experiments.map((e) => {
                    const unclear = e.ci_low <= 0;
                    const inside = e.model_weekly_loss >= e.ci_low && e.model_weekly_loss <= e.ci_high;
                    return (
                      <tr key={e.id}>
                        <td>{names[e.channel_id]}</td>
                        <td className="r">{num(e.measured_weekly_loss)}</td>
                        <td className="r">{num(e.model_weekly_loss)}</td>
                        <td>{unclear ? "Test too noisy to tell" : inside ? "Within the measured range" : "Outside the measured range"}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </Reveal>
        )}

        {report && (
          <Reveal>
            <h2>Forecast error on weeks it had not seen</h2>
            <p>Lower is better. The last {report.holdout_weeks} weeks were held back.</p>
            <BarList rows={[
              { name: "This model", value: report.test_mape, text: pct(report.test_mape, 1) },
              { name: "Gradient boosting", value: report.test_mape_gradient_boosting, text: pct(report.test_mape_gradient_boosting, 1) },
              { name: "Same week last year", value: report.test_mape_same_week_last_year, text: pct(report.test_mape_same_week_last_year, 1) },
            ]} />
            <p className="note">Real data will fit worse: the synthetic data follows the same curve shapes as the model.</p>
          </Reveal>
        )}

        <Reveal>
          <h2>Go straight to your question</h2>
          <ul className="places">
            {PLACES.map(([to, title, text]) => <li key={to}><Link to={to}><b>{title}</b><span>{text}</span></Link></li>)}
          </ul>
        </Reveal>

        <Reveal>
          <h2>Know what the numbers are</h2>
          <p>Sales, spend and results here are generated to test the method. They say nothing about Star Health. Competitor facts come from public sources.</p>
          <p>Small channels are estimated less reliably than large ones. Run a regional test before moving money on a low-confidence result.</p>
        </Reveal>

        <Reveal className="close">
          <h2>Start with the overview</h2>
          <p><Link className="button" to="/overview">Open dashboard</Link></p>
        </Reveal>
      </main>
    </div>
  );
}
