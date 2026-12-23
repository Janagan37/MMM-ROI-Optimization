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

/** Fixed colour per channel: colour follows the entity, never its rank. */
export const CHANNELS = ["google", "meta", "youtube", "tv", "print", "affiliate", "email", "sms"];
export const channelColor = (id) => `var(--s${CHANNELS.indexOf(id) + 1 || 1})`;

/** [{month, key, value}] -> [{month, key1: v, key2: v}] */
export function pivot(rows, x, key, value) {
  const out = new Map();
  for (const r of rows) {
    if (!out.has(r[x])) out.set(r[x], { [x]: r[x] });
    out.get(r[x])[r[key]] = r[value];
  }
  return [...out.values()];
}
