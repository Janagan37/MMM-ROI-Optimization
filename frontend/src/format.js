const nf = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });
const missing = (v) => v === null || v === undefined || Number.isNaN(v);

export const num = (v) => (missing(v) ? "n/a" : nf.format(v));
const digits = (d, otherwise) => (typeof d === "number" ? d : otherwise);   // tables pass the row second
export const dec = (v, d) => (missing(v) ? "n/a" : v.toFixed(digits(d, 2)));
export const pct = (v, d) => (missing(v) ? "n/a" : `${(v * 100).toFixed(digits(d, 0))}%`);
export const signed = (v) => {
  if (missing(v)) return "n/a";
  const whole = Math.round(v * 100) || 0;   // never "-0%"
  return `${whole > 0 ? "+" : ""}${whole}%`;
};
export const rupees = (v) => (missing(v) ? "n/a" : `₹${nf.format(v)}`);
export const crore = (v) => (missing(v) ? "n/a" : `₹${(v / 1e7).toLocaleString("en-IN", { maximumFractionDigits: 1 })} cr`);
export const lakhToCrore = (v) => (missing(v) ? "n/a" : crore(v * 1e5));
/** Indian units, never stacked: 1,100 Cr rather than 1.1KCr. */
export const compact = (v) => {
  const a = Math.abs(v);
  const [by, unit] = a >= 1e7 ? [1e7, " Cr"] : a >= 1e5 ? [1e5, " L"] : a >= 1e3 ? [1e3, "K"] : [1, ""];
  return `${(v / by).toLocaleString("en-IN", { maximumFractionDigits: 1 })}${unit}`;
};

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
/** "2026-12-14" becomes "14 Dec 2026". */
export const day = (v) => `${+v.slice(8, 10)} ${MONTHS[v.slice(5, 7) - 1]} ${v.slice(0, 4)}`;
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

/** Rupees in lakh below a crore, so a few lakh does not read as "₹0 cr". */
export const money = (v) => (v == null || Math.abs(v) >= 1e7 ? crore(v) : `${v < 0 ? "−" : ""}₹${(Math.abs(v) / 1e5).toFixed(1)} lakh`);
