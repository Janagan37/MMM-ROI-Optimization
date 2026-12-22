import { dateOf } from "./model.js";

export const $ = (id) => document.getElementById(id);
export const fmt0 = (v) => Math.round(v).toLocaleString("en-IN");
export const fmt1 = (v) =>
  v.toLocaleString("en-IN", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
export const pct = (v) => (v >= 0 ? "" : "−") + Math.abs(v).toFixed(0) + "%";
export const crore = (lakh) => lakh / 100;
export const wkLabel = (t) =>
  dateOf(Math.round(t)).toLocaleDateString("en-GB", {
    month: "short",
    year: "2-digit",
    timeZone: "UTC",
  });

/** Render a list of [value, caption] pairs as summary tiles. */
export const tiles = (id, items) => {
  $(id).innerHTML = items
    .map(([b, s]) => `<div class="tile"><b>${b}</b><span>${s}</span></div>`)
    .join("");
};
