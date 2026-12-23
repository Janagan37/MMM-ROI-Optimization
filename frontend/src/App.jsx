import { useEffect } from "react";
import { Link, NavLink, Route, Routes, useLocation, useSearchParams } from "react-router-dom";
import { useApi } from "./api.js";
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
import Validation from "./pages/Validation.jsx";

// [path, label, component, filters that apply to the page], grouped as they appear in the menu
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
    ["/recommendations", "Recommendations", Recommendations, []],
    ["/validation", "Model validation", Validation, []],
  ]],
];
const PAGES = GROUPS.flatMap(([, pages]) => pages);

function FilterBar({ meta, allowed }) {
  const [params, setParams] = useSearchParams();
  if (!allowed.length) return null;
  const set = (key, value) => {
    const next = new URLSearchParams(params);
    value ? next.set(key, value) : next.delete(key);
    if (key === "channel" || key === "product") next.delete("campaign");
    setParams(next, { replace: true });
  };
  const select = (key, label, options) => allowed.includes(key) && (
    <label key={key}>{label}
      <select value={params.get(key) ?? ""} onChange={(e) => set(key, e.target.value)}>
        <option value="">All</option>
        {options.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
      </select>
    </label>
  );
  const campaigns = meta.campaigns
    .filter((c) => (!params.get("channel") || c.channel_id === params.get("channel"))
      && (!params.get("product") || c.product_id === params.get("product")))
    .map((c) => ({ id: c.id, name: c.id }));
  return (
    <div className="filters">
      {["start", "end"].filter((k) => allowed.includes(k)).map((k) => (
        <label key={k}>{k === "start" ? "From" : "To"}
          <input type="date" min={meta.date_min} max={meta.date_max} value={params.get(k) ?? ""} onChange={(e) => set(k, e.target.value)} />
        </label>
      ))}
      {select("product", "Product", meta.products)}
      {select("channel", "Channel", meta.channels)}
      {select("region", "Region", meta.regions)}
      {select("campaign", "Campaign", campaigns)}
      {[...params.keys()].length > 0 && <button type="button" onClick={() => setParams({}, { replace: true })}>Clear</button>}
    </div>
  );
}

function Screen({ Component, allowed, meta }) {
  const [params] = useSearchParams();
  const query = new URLSearchParams([...params].filter(([k]) => allowed.includes(k))).toString();
  return (
    <>
      <FilterBar meta={meta} allowed={allowed} />
      <Component meta={meta} query={query} />
    </>
  );
}

function Dashboard() {
  const { data: meta, error } = useApi("meta");
  const [params] = useSearchParams();
  return (
    <div className="shell">
      <a className="skip" href="#content">Skip to content</a>
      <nav aria-label="Dashboard">
        <Link className="brand" to="/">Marketing Intelligence<small>Star Health prototype</small></Link>
        {GROUPS.map(([group, pages]) => (
          <div className="group" key={group}>
            <span>{group}</span>
            {pages.map(([path, label]) => (
              <NavLink key={path} to={{ pathname: path, search: params.toString() }} end>{label}</NavLink>
            ))}
          </div>
        ))}
      </nav>
      <main id="content">
        <div className="flag">
          <strong>Synthetic data.</strong> Sales, spend, ROI and sentiment here are generated for method testing.
          None of it is Star Health data. Only the competitor page holds public information.
        </div>
        {error && <div className="error" role="alert">{error}</div>}
        {!error && !meta && <p className="note loading">Loading…</p>}
        {meta && (
          <Routes>
            {PAGES.map(([path, , Component, allowed]) => (
              <Route key={path} path={path} element={<Screen Component={Component} allowed={allowed} meta={meta} />} />
            ))}
            <Route path="*" element={<p>Page not found. <Link to="/overview">Go to the overview</Link>.</p>} />
          </Routes>
        )}
      </main>
    </div>
  );
}

export default function App() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
    const page = PAGES.find(([path]) => path === pathname);
    document.title = page ? `${page[1]} · Marketing Intelligence` : "Marketing Intelligence & ROI Platform";
  }, [pathname]);
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="*" element={<Dashboard />} />
    </Routes>
  );
}
