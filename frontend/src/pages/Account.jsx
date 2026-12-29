import { useEffect, useState, useSyncExternalStore } from "react";
import { useLocation } from "react-router-dom";
import { Card, Page } from "../components/ui.jsx";

/* Profile and settings are kept in this browser only: the prototype has no sign-in or user accounts. */
const KEY = "planner-preferences";
const DEFAULTS = { name: "", role: "", team: "", textSize: "100%", margin: "", flex: 30 };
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
      <ProfileCard />
      <Card title="Display">
        <div className="form">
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
      <Card title="Reset">
        <button type="button" onClick={() => savePreferences({ textSize: DEFAULTS.textSize, margin: DEFAULTS.margin, flex: DEFAULTS.flex })}>
          Reset settings to standard
        </button>
      </Card>
      <HelpCards />
    </Page>
  );
}

const WORDS = [
  ["Incremental policies", "Sales that would not have happened without the marketing, as estimated by the model."],
  ["ROMI", "Return on marketing money. +50% means ₹100 spent brought back the ₹100 and ₹50 more in contribution profit."],
  ["CAC", "Cost to acquire one customer: spend divided by the policies it is credited with."],
  ["Contribution", "What a policy leaves after margin and commission, before media spend."],
  ["Attributed", "What an ad platform or last click claims. It is not proof the ad caused the sale."],
  ["Adstock and saturation", "Advertising keeps working for a while, and each extra rupee brings a little less than the one before."],
];

function HelpCards() {
  return (
    <div id="help">
      <Card title="Help: where to find things">
        <ul>
          <li><b>Results</b>: what was sold, and what marketing added and returned.</li>
          <li><b>Market</b>: competitors, outside factors, and what people search for and say.</li>
          <li><b>Decide</b>: renewals, budget, recommendations, and how far to trust the model.</li>
          <li><b>Search a policy</b>, at the top of every page, opens that policy's history.</li>
        </ul>
      </Card>
      <Card title="Words used here">
        <dl className="words">
          {WORDS.map(([word, meaning]) => <div key={word}><dt>{word}</dt><dd>{meaning}</dd></div>)}
        </dl>
      </Card>
    </div>
  );
}
