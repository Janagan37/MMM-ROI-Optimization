import { crore } from "./format.js";

const KEY = "mmm-roi-optimization:v1";

export const state = { tab: "overview", profit: 6000, bud: 100, flex: 50, wi: null };

export function loadState(nc) {
  try {
    const d = JSON.parse(localStorage.getItem(KEY) || "null");
    if (!d || typeof d !== "object") return;
    ["profit", "bud", "flex"].forEach((k) => {
      if (typeof d[k] === "number") state[k] = d[k];
    });
    if (Array.isArray(d.wi) && d.wi.length === nc) state.wi = d.wi.map(Number);
    if (typeof d.tab === "string") state.tab = d.tab;
  } catch (e) {
    /* ignore corrupt or unavailable storage */
  }
}

export function save() {
  try {
    localStorage.setItem(KEY, JSON.stringify(state));
  } catch (e) {
    /* storage unavailable */
  }
}

/** Economics of a yearly spend (₹ lakh) that yields `pol` incremental policies. */
export function profitOf(spendLakhYr, pol) {
  const inc = (pol * state.profit) / 1e7,
    sp = crore(spendLakhYr);
  return { inc, sp, net: inc - sp, romi: sp > 0 ? ((inc - sp) / sp) * 100 : 0 };
}
