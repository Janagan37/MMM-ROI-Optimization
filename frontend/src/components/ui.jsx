import { createContext, useContext, useState } from "react";
import { useApi } from "../api.js";
import { downloadCsv } from "../csv.js";
import { usePreferences } from "../pages/Account.jsx";

/** The filter bar, placed by the page so that it follows the title and intro. */
export const Filters = createContext(null);

export function Page({ title, intro, children }) {
  const filters = useContext(Filters);
  return (
    <section>
      <h1>{title}</h1>
      {intro && <p className="intro">{intro}</p>}
      {filters}
      {children}
    </section>
  );
}

export function Card({ title, note, children }) {
  return (
    <div className="card">
      {title && <h2>{title}</h2>}
      {children}
      {note && <p className="note">{note}</p>}
    </div>
  );
}

/** Each item is [label, value, hint] or {label, value, hint, change, about: {meaning, evidence}}. */
export function Tiles({ items }) {
  return (
    <div className="tiles">
      {items.map((item) => {
        const { label, value, hint, change, about } = Array.isArray(item)
          ? { label: item[0], value: item[1], hint: item[2] } : item;
        return (
          <div className="tile" key={label}>
            <span>{label}</span>
            <strong>{value}</strong>
            {change}
            {hint && <small>{hint}</small>}
            {about && (
              <details className="how">
                <summary>{about.evidence === "recorded" ? "Recorded" : about.evidence === "assumption" ? "Assumption" : "Model estimate"}<span className="hidden">: how {label} is calculated</span></summary>
                <p>{about.meaning}</p>
              </details>
            )}
          </div>
        );
      })}
    </div>
  );
}

function compare(a, b) {
  return typeof a === "number" && typeof b === "number" ? a - b : String(a).localeCompare(String(b), "en-IN", { numeric: true });
}

/** columns: [{key, label, format, num, wide, sortable}]. `sortable={false}` on the table keeps its own order. `all` is downloaded when only some of the rows are shown.
 *  `fold` tucks the table away, for tables that repeat what a chart above already shows. */
export function Table({ columns, rows, all, fold, sortable = true, search, pageSize = 25 }) {
  const [sort, setSort] = useState(null);   // {key, down}; null keeps the order the data came in
  const [find, setFind] = useState("");
  const [page, setPage] = useState(0);
  if (!rows?.length) return <p className="empty">Nothing to show for this selection. Try a wider period, or clear a filter.</p>;
  const name = window.location.pathname.slice(1) || "table";
  const cls = (c) => (c.num ? "r" : c.wide ? "wide" : c.text ? "text" : undefined);
  // Positions are sorted, not rows, so that each row keeps its identity (and any box being typed in).
  const order = rows.map((_, i) => i);
  if (sort) order.sort((i, j) => {
    const a = rows[i][sort.key], b = rows[j][sort.key];
    if (a == null || b == null) return (a == null) - (b == null);   // blanks stay at the bottom
    return compare(a, b) * (sort.down ? -1 : 1);
  });
  const wanted = find.trim().toLowerCase();
  const found = wanted ? order.filter((i) => columns.some((c) => String(rows[i][c.key] ?? "").toLowerCase().includes(wanted))) : order;
  const pages = Math.max(1, Math.ceil(found.length / pageSize));
  const at = Math.min(page, pages - 1);
  const shown = found.slice(at * pageSize, (at + 1) * pageSize);
  // first click: largest numbers or A to Z; second: the other way; third: as before
  const next = (c) => setSort((s) => (s?.key !== c.key ? { key: c.key, down: !!c.num }
    : s.down === !!c.num ? { key: c.key, down: !s.down } : null));
  const table = (
    <>
      <div className="tableactions">
        {search && <input type="search" className="find" placeholder={`Search ${columns[0].label.toLowerCase()}`} aria-label={`Search ${columns[0].label.toLowerCase()}`}
          value={find} onChange={(e) => { setFind(e.target.value); setPage(0); }} />}
        <button type="button" onClick={() => downloadCsv(name, columns, all ?? found.map((i) => rows[i]))}>Download CSV</button>
      </div>
      <div className="tablebox" tabIndex={0} role="region" aria-label={`Table of ${columns[0].label.toLowerCase()}`}>
        <table>
          <thead>
            <tr>
              {columns.map((c) => {
                const state = sort?.key === c.key ? (sort.down ? "descending" : "ascending") : null;
                if (!sortable || c.sortable === false) return <th key={c.key} scope="col" className={cls(c)}>{c.label}</th>;
                return (
                  <th key={c.key} scope="col" className={cls(c)} aria-sort={state ?? "none"}>
                    <button type="button" className="sort" title={`Sort by ${c.label.toLowerCase()}`} onClick={() => next(c)}>
                      {c.label}<span aria-hidden="true">{state === "descending" ? "▼" : state === "ascending" ? "▲" : "↕"}</span>
                    </button>
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {shown.map((i) => (
              <tr key={i}>
                {columns.map((c, j) => {
                  const Cell = j === 0 ? "th" : "td";
                  return <Cell key={c.key} scope={j === 0 ? "row" : undefined} className={cls(c)}>{c.format ? c.format(rows[i][c.key], rows[i]) : rows[i][c.key]}</Cell>;
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!found.length && <p className="empty">Nothing matches “{find}”.</p>}
      {pages > 1 && (
        <div className="pager">
          <button type="button" disabled={at === 0} onClick={() => setPage(at - 1)}>Previous</button>
          <span>Page {at + 1} of {pages}</span>
          <button type="button" disabled={at === pages - 1} onClick={() => setPage(at + 1)}>Next</button>
        </div>
      )}
    </>
  );
  return fold ? <details><summary>Show the table</summary>{table}</details> : table;
}

/** Grey shapes where the figures and chart will appear, so the page does not jump when they do. */
export function Loading() {
  return (
    <div className="loading" role="status">
      <span className="hidden">Loading…</span>
      <div className="tiles" aria-hidden="true">{[1, 2, 3, 4].map((n) => <div className="tile skeleton" key={n} />)}</div>
      <div className="card skeleton" aria-hidden="true" />
    </div>
  );
}

/** Loads one endpoint and renders children with the data, keeping the old view while reloading. */
export function Load({ path, version, children }) {
  const { data, error, loading } = useApi(path, version);
  if (error) return <div className="error" role="alert">{error}</div>;
  if (!data) return <Loading />;
  return <div className={loading ? "stale" : ""}>{children(data)}</div>;
}

/** A name and comment before anything is recorded. `actions` are [value, label]. */
export function SignForm({ actions, onSave, label = "Comment" }) {
  const { name: saved } = usePreferences();
  const [name, setName] = useState(saved);
  const [comment, setComment] = useState("");
  const [state, setState] = useState({ error: null, done: null, busy: false });
  const act = async (value, title) => {
    setState({ error: null, done: null, busy: true });
    try {
      await onSave(value, { name, comment });
      setComment("");
      setState({ error: null, done: `${title}: saved.`, busy: false });
    } catch (e) {
      setState({ error: e.message, done: null, busy: false });
    }
  };
  return (
    <form className="sign" onSubmit={(e) => e.preventDefault()}>
      <label>Your name<input value={name} maxLength={60} autoComplete="name" onChange={(e) => setName(e.target.value)} /></label>
      <label>{label}<input value={comment} maxLength={1000} onChange={(e) => setComment(e.target.value)} /></label>
      <div className="row">
        {actions.map(([value, title]) => <button type="button" key={value} disabled={state.busy || !name.trim()} onClick={() => act(value, title)}>{title}</button>)}
      </div>
      {!name.trim() && <p className="note">Enter your name to use these.</p>}
      {state.error && <p className="error" role="alert">{state.error}</p>}
      <p className="note" role="status">{state.done}</p>
    </form>
  );
}
