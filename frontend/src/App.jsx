import { useEffect, useRef, useState } from "react";
import { Link, NavLink, Navigate, Route, Routes, useLocation, useSearchParams } from "react-router-dom";
import { useApi } from "./api.js";
import { Filters, Loading } from "./components/ui.jsx";
import { day } from "./format.js";
import Icon from "./components/icons.jsx";
import ThemeButton from "./components/ThemeButton.jsx";
import Landing from "./pages/Landing.jsx";
import Overview from "./pages/Overview.jsx";
import Products from "./pages/Products.jsx";
import Channels from "./pages/Channels.jsx";
import Roi from "./pages/Roi.jsx";
import Competitors from "./pages/Competitors.jsx";
import External from "./pages/External.jsx";
import Trends from "./pages/Trends.jsx";
import Budget from "./pages/Budget.jsx";
import Recommendations from "./pages/Recommendations.jsx";
import Retention from "./pages/Retention.jsx";
import Policy, { PolicySearch } from "./pages/Policy.jsx";
import { Settings, initials, savePreferences, usePreferences, useTheme } from "./pages/Account.jsx";
import Validation from "./pages/Validation.jsx";
import DataQuality from "./pages/DataQuality.jsx";
import Experiments from "./pages/Experiments.jsx";
import Activity from "./pages/Activity.jsx";
import Campaign from "./pages/Campaign.jsx";

// [path, label, component, filters that apply to the page]; the path also names the menu icon, grouped as they appear in the menu
const GROUPS = [
  ["Results", [
    ["/overview", "Executive overview", Overview, ["start", "end", "region", "product", "channel", "campaign"]],
    ["/products", "Insurance products", Products, ["start", "end", "region", "product"]],
    ["/channels", "Marketing channels", Channels, ["start", "end", "region", "product", "channel", "campaign"]],
    ["/roi", "ROI and contribution", Roi, ["start", "end", "region", "product", "channel", "campaign"]],
  ]],
  ["Market", [
    ["/competitors", "Competitor intelligence", Competitors, []],
    ["/external", "External factors", External, ["start", "end", "region"]],
    ["/trends", "Social and search trends", Trends, ["start", "end", "region"]],
  ]],
  ["Decide", [
    ["/retention", "Customer retention", Retention, []],
    ["/budget", "Budget optimization", Budget, []],
    ["/campaign", "Campaign planner", Campaign, []],
    ["/recommendations", "Recommendations", Recommendations, []],
    ["/experiments", "Experiments", Experiments, []],
  ]],
  ["Trust", [
    ["/validation", "Model validation", Validation, []],
    ["/data-quality", "Data quality", DataQuality, []],
    ["/activity", "Activity history", Activity, []],
  ]],
];
const PAGES = GROUPS.flatMap(([, pages]) => pages);
const TITLES = { "/policy": "Product history", "/settings": "Settings" };

function ToTop() {
  const [far, setFar] = useState(false);
  useEffect(() => {
    const check = () => setFar(window.scrollY > 600);
    window.addEventListener("scroll", check, { passive: true });
    return () => window.removeEventListener("scroll", check);
  }, []);
  return far && <button type="button" className="totop" onClick={() => window.scrollTo({ top: 0 })}>Back to top</button>;
}

/** The notice behind the header chip. Closes on Escape or a click elsewhere, like any pop-up. */
function SyntheticNotice() {
  const box = useRef(null);
  useEffect(() => {
    const close = (e) => {
      if (e.type === "keydown" ? e.key !== "Escape" : box.current.contains(e.target)) return;
      box.current.open = false;
    };
    document.addEventListener("keydown", close);
    document.addEventListener("pointerdown", close);
    return () => { document.removeEventListener("keydown", close); document.removeEventListener("pointerdown", close); };
  }, []);
  return (
    <details className="synthetic" ref={box}>
      <summary><Icon name="info" size={16} />Synthetic data</summary>
      <p>Sales, spend, ROI and sentiment here are generated for method testing. None of it is Star Health data. Only the competitor page holds public information.</p>
    </details>
  );
}

/** Search and the way to your profile, on every dashboard page. */
function TopBar({ meta }) {
  const { pathname, search } = useLocation();
  const { name, role, navHidden } = usePreferences();
  return (
    <header className="topbar">
      <button type="button" className="iconbutton sidetoggle" aria-expanded={!navHidden} aria-controls="sidebar"
        aria-label={navHidden ? "Show menu" : "Hide menu"} title={navHidden ? "Show menu" : "Hide menu"}
        onClick={() => savePreferences({ navHidden: !navHidden })}><Icon name="menu" /></button>
      {meta ? <PolicySearch key={pathname + search} products={meta.products} /> : <span />}
      <SyntheticNotice />
      <ThemeButton />
      <Link className="userlink" to="/settings" aria-label={name ? `Settings for ${name}` : "Settings and profile"}>
        <span className="avatar" aria-hidden="true">{initials(name) || "?"}</span>
        <span>{name || "Your profile"}{role && <small>{role}</small>}</span>
      </Link>
    </header>
  );
}

const monthName = (m) => new Date(`${m}-01T00:00:00`).toLocaleString("en-GB", { month: "short", year: "numeric" });
const lastDay = (m) => `${m}-${new Date(+m.slice(0, 4), +m.slice(5), 0).getDate()}`;
function monthsBetween(first, last) {
  const months = [];
  for (let y = +first.slice(0, 4), m = +first.slice(5, 7); `${y}-${String(m).padStart(2, "0")}` <= last.slice(0, 7); m === 12 ? (y++, m = 1) : m++) {
    months.push(`${y}-${String(m).padStart(2, "0")}`);
  }
  return months;
}

function FilterBar({ meta, allowed }) {
  const [params, setParams] = useSearchParams();
  if (!allowed.length) return null;
  const set = (key, value) => {
    const next = new URLSearchParams(params);
    value ? next.set(key, value) : next.delete(key);
    if (key === "channel" || key === "product") next.delete("campaign");
    setParams(next, { replace: true });
  };
  const select = (key, label, all, options) => allowed.includes(key) && (
    <label key={key}>{label}
      <select className={params.has(key) ? "chosen" : undefined} value={params.get(key) ?? ""} onChange={(e) => set(key, e.target.value)}>
        <option value="">{all}</option>
        {options.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
      </select>
    </label>
  );
  const campaigns = meta.campaigns
    .filter((c) => (!params.get("channel") || c.channel_id === params.get("channel"))
      && (!params.get("product") || c.product_id === params.get("product")))
    .map((c) => ({ id: c.id, name: c.id }));
  const nameIn = (list, id) => list.find((o) => o.id === id)?.name ?? id;
  const chosen = allowed.filter((k) => params.has(k)).map((k) => {
    const v = params.get(k);
    if (k === "start") return `from ${monthName(v.slice(0, 7))}`;
    if (k === "end") return `to ${monthName(v.slice(0, 7))}`;
    return nameIn({ product: meta.products, channel: meta.channels, region: meta.regions, campaign: campaigns }[k], v);
  });
  return (
    <div className="filters">
      {["start", "end"].filter((k) => allowed.includes(k)).map((k) => {
        const from = k === "start";
        const other = params.get(from ? "end" : "start")?.slice(0, 7);
        return (
          <label key={k}>{from ? "From" : "To"}
            <select className={params.has(k) ? "chosen" : undefined} value={params.get(k)?.slice(0, 7) ?? ""}
              onChange={(e) => set(k, e.target.value && (from ? `${e.target.value}-01` : lastDay(e.target.value)))}>
              <option value="">{from ? "First month" : "Latest month"}</option>
              {monthsBetween(meta.date_min, meta.date_max).map((m) => (
                <option key={m} value={m} disabled={!!other && (from ? m > other : m < other)}>{monthName(m)}</option>
              ))}
            </select>
          </label>
        );
      })}
      {select("product", "Product", "All products", meta.products)}
      {select("channel", "Channel", "All channels", meta.channels)}
      {select("region", "Region", "All regions", meta.regions)}
      {select("campaign", "Campaign", "All campaigns", campaigns)}
      {allowed.some((k) => params.has(k)) && <button type="button" onClick={() => {
        const next = new URLSearchParams(params);
        allowed.forEach((k) => next.delete(k));
        setParams(next, { replace: true });
      }}>Clear filters</button>}
      {chosen.length > 0 && <p className="showing" role="status">Showing only: {chosen.join(" · ")}</p>}
    </div>
  );
}

function Screen({ Component, allowed, meta }) {
  const [params] = useSearchParams();
  const query = new URLSearchParams([...params].filter(([k]) => allowed.includes(k))).toString();
  return (
    <Filters.Provider value={<FilterBar meta={meta} allowed={allowed} />}>
      <Component meta={meta} query={query} />
    </Filters.Provider>
  );
}

function Dashboard() {
  const { data: meta, error } = useApi("meta");
  const [params] = useSearchParams();
  const { pathname } = useLocation();
  const { navHidden } = usePreferences();
  const [openOn, setOpenOn] = useState(null);   // the small-screen menu closes itself on a new page
  const open = openOn === pathname;
  return (
    <div className={navHidden ? "shell collapsed" : "shell"}>
      <a className="skip" href="#content">Skip to content</a>
      <nav id="sidebar" aria-label="Dashboard">
        <Link className="brand" to="/">Marketing ROI and Budget Planner<small>Star Health prototype</small></Link>
        <button type="button" className="menubutton" aria-expanded={open} aria-controls="menu"
          onClick={() => setOpenOn(open ? null : pathname)}><Icon name="menu" />{open ? "Close" : "Menu"}</button>
        <div id="menu" className={open ? "menu open" : "menu"}>
          {GROUPS.map(([group, pages]) => (
            <div className="group" key={group}>
              <span>{group}</span>
              {pages.map(([path, label]) => (
                <NavLink key={path} to={{ pathname: path, search: params.toString() }} end><Icon name={path.slice(1)} />{label}</NavLink>
              ))}
            </div>
          ))}
          <div className="group bottom">
            <NavLink to="/settings"><Icon name="settings" />Settings</NavLink>
          </div>
        </div>
      </nav>
      <div className="column">
      <TopBar meta={meta} />
      <main id="content">
        {error && <div className="error" role="alert">{error}</div>}
        {!error && !meta && <Loading />}
        {meta && (
          <Routes>
            {PAGES.map(([path, , Component, allowed]) => (
              <Route key={path} path={path} element={<Screen Component={Component} allowed={allowed} meta={meta} />} />
            ))}
            <Route path="/policy" element={<Screen Component={Policy} allowed={["region"]} meta={meta} />} />
            <Route path="/settings" element={<Settings meta={meta} />} />
            <Route path="/profile" element={<Navigate to="/settings" replace />} />
            <Route path="/help" element={<Navigate to="/settings#help" replace />} />
            <Route path="*" element={<p>Page not found. <Link to="/overview">Go to the overview</Link>.</p>} />
          </Routes>
        )}
      </main>
      <footer className="foot">
        <span>Marketing ROI and Budget Planner · Prototype on synthetic data
          {meta && ` · Data to week of ${day(meta.data_through)} · Model run ${meta.run_id}, ${day(meta.trained_at)}`}</span>
        <Link to="/settings#help">What do ROMI, incremental and CAC mean?</Link>
      </footer>
      <ToTop />
      </div>
    </div>
  );
}

export default function App() {
  const { pathname } = useLocation();
  const { textSize } = usePreferences();
  const theme = useTheme();
  useEffect(() => { document.documentElement.dataset.theme = theme; }, [theme]);
  useEffect(() => { document.documentElement.style.fontSize = textSize; }, [textSize]);
  useEffect(() => {
    window.scrollTo(0, 0);
    const page = PAGES.find(([path]) => path === pathname);
    const title = TITLES[pathname] ?? page?.[1];
    document.title = title ? `${title} · Marketing ROI and Budget Planner` : "Marketing ROI and Budget Planner";
  }, [pathname]);
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="*" element={<Dashboard />} />
    </Routes>
  );
}
