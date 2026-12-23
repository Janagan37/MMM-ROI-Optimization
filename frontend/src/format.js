const nf = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });
const missing = (v) => v === null || v === undefined || Number.isNaN(v);

export const num = (v) => (missing(v) ? "n/a" : nf.format(v));
export const dec = (v, d = 2) => (missing(v) ? "n/a" : v.toFixed(d));
export const pct = (v, d = 0) => (missing(v) ? "n/a" : `${(v * 100).toFixed(d)}%`);
export const signed = (v) => (missing(v) ? "n/a" : `${v > 0 ? "+" : ""}${(v * 100).toFixed(0)}%`);
export const rupees = (v) => (missing(v) ? "n/a" : `₹${nf.format(v)}`);
export const crore = (v) => (missing(v) ? "n/a" : `₹${(v / 1e7).toLocaleString("en-IN", { maximumFractionDigits: 1 })} cr`);
export const lakhToCrore = (v) => (missing(v) ? "n/a" : crore(v * 1e5));
export const compact = (v) => new Intl.NumberFormat("en-IN", { notation: "compact", maximumFractionDigits: 1 }).format(v);

/** Eleven channels cannot be told apart in one stacked chart, so it shows four groups. */
const GROUPS = [
  ["tv", "Television", ["tv"]],
  ["digital", "Digital (Google, Meta, YouTube, affiliate)", ["google", "meta", "youtube", "affiliate"]],
  ["offline", "Print, radio, outdoor, cinema", ["print", "radio", "outdoor", "cinema"]],
  ["direct", "Email and SMS", ["email", "sms"]],
];
export const groupSeries = GROUPS.map(([key, name], i) => ({ key, name, color: `var(--s${i + 1})` }));

export function groupData(rows, x, key, value) {
  const groupOf = Object.fromEntries(GROUPS.flatMap(([group, , ids]) => ids.map((id) => [id, group])));
  return pivot(rows.map((r) => ({ ...r, [key]: groupOf[r[key]] })), x, key, value);
}

/** The data starts and ends partway through a month, which draws as a false cliff. */
export function wholeMonths(rows, meta) {
  const partial = [meta.date_min.slice(0, 7), meta.date_max.slice(0, 7)];
  const whole = rows.filter((r) => !partial.includes(r.month));
  return whole.length ? whole : rows;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
/** "2024-03" or "2024-03-18" becomes "Mar ’24"; anything else is left alone. */
export function monthLabel(v) {
  const m = /^(\d{4})-(\d{2})(-\d{2})?$/.exec(v);
  return m ? `${MONTHS[m[2] - 1]} ’${m[1].slice(2)}` : v;
}

/** [{month, key, value}] -> [{month, key1: v, key2: v}] */
export function pivot(rows, x, key, value) {
  const out = new Map();
  for (const r of rows) {
    if (!out.has(r[x])) out.set(r[x], { [x]: r[x] });
    out.get(r[x])[r[key]] = (out.get(r[x])[r[key]] ?? 0) + r[value];
  }
  return [...out.values()];
}
