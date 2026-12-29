import { createContext, useContext, useState } from "react";
import { useApi } from "../api.js";
import { downloadCsv } from "../csv.js";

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

export function Tiles({ items }) {
  return (
    <div className="tiles">
      {items.map(([label, value, hint]) => (
        <div className="tile" key={label}>
          <span>{label}</span>
          <strong>{value}</strong>
          {hint && <small>{hint}</small>}
        </div>
      ))}
    </div>
  );
}

function compare(a, b) {
  return typeof a === "number" && typeof b === "number" ? a - b : String(a).localeCompare(String(b), "en-IN", { numeric: true });
}

/** columns: [{key, label, format, num, wide, sortable}]. `sortable={false}` on the table keeps its own order. `all` is downloaded when only some of the rows are shown.
 *  `fold` tucks the table away, for tables that repeat what a chart above already shows. */
export function Table({ columns, rows, all, fold, sortable = true }) {
  const [sort, setSort] = useState(null);   // {key, down}; null keeps the order the data came in
  if (!rows?.length) return <p className="empty">Nothing to show for this selection. Try a wider period, or clear a filter.</p>;
  const name = window.location.pathname.slice(1) || "table";
  const cls = (c) => (c.num ? "r" : c.wide ? "wide" : undefined);
  // Positions are sorted, not rows, so that each row keeps its identity (and any box being typed in).
  const order = rows.map((_, i) => i);
  if (sort) order.sort((i, j) => {
    const a = rows[i][sort.key], b = rows[j][sort.key];
    if (a == null || b == null) return (a == null) - (b == null);   // blanks stay at the bottom
    return compare(a, b) * (sort.down ? -1 : 1);
  });
  // first click: largest numbers or A to Z; second: the other way; third: as before
  const next = (c) => setSort((s) => (s?.key !== c.key ? { key: c.key, down: !!c.num }
    : s.down === !!c.num ? { key: c.key, down: !s.down } : null));
  const table = (
    <>
      <div className="tableactions">
        <button type="button" onClick={() => downloadCsv(name, columns, all ?? order.map((i) => rows[i]))}>Download CSV</button>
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
            {order.map((i) => (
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
export function Load({ path, children }) {
  const { data, error, loading } = useApi(path);
  if (error) return <div className="error" role="alert">{error}</div>;
  if (!data) return <Loading />;
  return <div className={loading ? "stale" : ""}>{children(data)}</div>;
}
