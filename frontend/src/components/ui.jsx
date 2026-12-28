import { useApi } from "../api.js";
import { downloadCsv } from "../csv.js";

export function Page({ title, intro, children }) {
  return (
    <section>
      <h1>{title}</h1>
      {intro && <p className="intro">{intro}</p>}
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

/** columns: [{key, label, format, num}]. `all` is downloaded when only some of the rows are shown. */
export function Table({ columns, rows, all }) {
  if (!rows?.length) return <p className="note">No data for this selection.</p>;
  const name = window.location.pathname.slice(1) || "table";
  return (
    <>
    <button type="button" className="csv" onClick={() => downloadCsv(name, columns, all ?? rows)}>Download CSV</button>
    <div className="tablebox">
      <table>
        <thead><tr>{columns.map((c) => <th key={c.key} className={c.num ? "r" : ""}>{c.label}</th>)}</tr></thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {columns.map((c) => (
                <td key={c.key} className={c.num ? "r" : ""}>{c.format ? c.format(row[c.key], row) : row[c.key]}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
    </>
  );
}

/** Loads one endpoint and renders children with the data, keeping the old view while reloading. */
export function Load({ path, children }) {
  const { data, error, loading } = useApi(path);
  if (error) return <div className="error" role="alert">{error}</div>;
  if (!data) return <p className="note loading">Loading…</p>;
  return <div className={loading ? "stale" : ""}>{children(data)}</div>;
}
