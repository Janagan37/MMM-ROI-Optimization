import { useEffect, useState, useSyncExternalStore } from "react";
import { Link, useLocation } from "react-router-dom";
import { accessKey, saveAccessKey, useApi } from "../api.js";
import { Card, Page } from "../components/ui.jsx";

/* Profile and settings are kept in this browser only: the prototype has no sign-in or user accounts. */
const KEY = "planner-preferences";
const DEFAULTS = { name: "", role: "", team: "", textSize: "100%", theme: "system", margin: "", flex: 30 };
const listeners = new Set();
let current;

function read() {
  if (!current) {
    try {
      current = { ...DEFAULTS, ...JSON.parse(localStorage.getItem(KEY)) };
    } catch {
      current = DEFAULTS;   // storage blocked or damaged
    }
  }
  return current;
}

export function savePreferences(changes) {
  current = { ...read(), ...changes };
  try {
    localStorage.setItem(KEY, JSON.stringify(current));
  } catch {
    // storage blocked: the choice still applies until the page is closed
  }
  listeners.forEach((f) => f());
}

export function usePreferences() {
  return useSyncExternalStore((f) => { listeners.add(f); return () => listeners.delete(f); }, read);
}

const darkQuery = () => window.matchMedia("(prefers-color-scheme: dark)");

/** "light" or "dark": the saved choice, otherwise whatever the computer is set to. */
export function useTheme() {
  const { theme } = usePreferences();
  const systemDark = useSyncExternalStore((f) => {
    const query = darkQuery();
    query.addEventListener("change", f);
    return () => query.removeEventListener("change", f);
  }, () => darkQuery().matches);
  if (theme === "light" || theme === "dark") return theme;
  return systemDark ? "dark" : "light";
}

export const initials = (name) => name.trim().split(/\s+/).slice(0, 2).map((w) => w[0]?.toUpperCase() ?? "").join("");

function ProfileCard() {
  const prefs = usePreferences();
  const [form, setForm] = useState({ name: prefs.name, role: prefs.role, team: prefs.team });
  const [saved, setSaved] = useState(false);
  const field = (key, label, auto) => (
    <label>{label}
      <input value={form[key]} maxLength={60} autoComplete={auto}
        onChange={(e) => { setForm((f) => ({ ...f, [key]: e.target.value })); setSaved(false); }} />
    </label>
  );
  return (
      <Card title="Profile" note="Shown in the top bar. There is no sign-in yet, so this is not a user account.">
        <form className="form" onSubmit={(e) => { e.preventDefault(); savePreferences(form); setSaved(true); }}>
          {field("name", "Name", "name")}
          {field("role", "Role", "organization-title")}
          {field("team", "Team", "off")}
          <button type="submit" className="primary">Save profile</button>
          <p role="status" className="note">{saved ? "Saved in this browser." : ""}</p>
        </form>
      </Card>
  );
}

export function Settings({ meta }) {
  const prefs = usePreferences();
  const { hash } = useLocation();
  useEffect(() => { document.getElementById(hash.slice(1))?.scrollIntoView(); }, [hash]);
  return (
    <Page title="Settings" intro="Your profile, display choices and help. Everything is kept in this browser only.">
      <div className="grid">
      <ProfileCard />
      <Card title="Display">
        <div className="form">
          <label>Theme
            <select value={prefs.theme} onChange={(e) => savePreferences({ theme: e.target.value })}>
              <option value="system">Same as this computer</option>
              <option value="light">Light</option>
              <option value="dark">Dark</option>
            </select>
          </label>
          <label>Text size
            <select value={prefs.textSize} onChange={(e) => savePreferences({ textSize: e.target.value })}>
              <option value="100%">Standard</option>
              <option value="112.5%">Large</option>
              <option value="125%">Extra large</option>
            </select>
          </label>
        </div>
      </Card>
      <Card title="Budget planner defaults" note="These set where the sliders on Budget optimization start. Other pages keep the standard margin.">
        <div className="form">
          <label>Contribution margin (assumption)
            <select value={prefs.margin} onChange={(e) => savePreferences({ margin: e.target.value })}>
              <option value="">Standard ({Math.round(meta.default_margin * 100)}%)</option>
              {[30, 35, 40, 45, 50].map((m) => <option key={m} value={String(m / 100)}>{m}%</option>)}
            </select>
          </label>
          <label>Largest change per channel
            <select value={prefs.flex} onChange={(e) => savePreferences({ flex: Number(e.target.value) })}>
              {[10, 20, 30, 50].map((f) => <option key={f} value={f}>±{f}%</option>)}
            </select>
          </label>
        </div>
      </Card>
      <AccessCard />
      <Card title="Data, model and history">
        <p className="row"><Link to="/data-quality">Data quality</Link><Link to="/validation">Model validation</Link><Link to="/activity">Audit history</Link></p>
      </Card>
      <Card title="Reset">
        <button type="button" onClick={() => savePreferences({ textSize: DEFAULTS.textSize, theme: DEFAULTS.theme, margin: DEFAULTS.margin, flex: DEFAULTS.flex })}>
          Reset settings to standard
        </button>
      </Card>
      </div>
      <HelpCards metrics={meta.metrics} />
    </Page>
  );
}

// The metrics come from the API, so this list and the tiles cannot say different things.
const WORDS = [
  ["CAC", "Cost to acquire one customer: spend divided by the policies it is credited with."],
  ["Attributed", "What an ad platform or last click claims. It is not proof the ad caused the sale."],
  ["Adstock and saturation", "Advertising keeps working for a while, and each extra rupee brings a little less than the one before."],
];

function AccessCard() {
  const [key, setKey] = useState(accessKey);
  const [saved, setSaved] = useState(0);
  const who = useApi("whoami", saved);
  return (
    <Card title="Access and roles" note="Users and roles are set on the server (APP_USERS). The key is kept in this browser. This is a prototype scheme, not single sign-on.">
      {who.data && (
        <p>{!who.data.access_control ? "Access control is off: everything is open, and names are recorded as typed, not verified."
          : who.data.role ? `Signed in as ${who.data.name}, role: ${who.data.role}.` : "Access control is on. Enter your key to approve, review or see customer records."}</p>
      )}
      <form className="form" onSubmit={(e) => { e.preventDefault(); saveAccessKey(key.trim()); setSaved((v) => v + 1); }}>
        <label>Access key<input type="password" value={key} autoComplete="off" maxLength={200} onChange={(e) => setKey(e.target.value)} /></label>
        <button type="submit">Save key</button>
      </form>
    </Card>
  );
}

function HelpCards({ metrics }) {
  const words = [...Object.values(metrics).map((d) => [d.label, d.meaning]), ...WORDS];
  return (
    <div id="help">
      <Card title="Help: where to find things">
        <ul>
          <li><b>Results</b>: what was sold, and what marketing added and returned.</li>
          <li><b>Market</b>: competitors, outside factors, and what people search for and say.</li>
          <li><b>Decide</b>: renewals, budget, recommendations and experiments.</li>
          <li><b>Trust</b>: model accuracy, data quality and the history of decisions.</li>
          <li><b>Search a product</b>, at the top of every page, opens that product's history.</li>
        </ul>
      </Card>
      <Card title="Words used here">
        <dl className="words">
          {words.map(([word, meaning]) => <div key={word}><dt>{word}</dt><dd>{meaning}</dd></div>)}
        </dl>
      </Card>
    </div>
  );
}
