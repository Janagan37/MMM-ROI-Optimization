import { NC, resp, sum } from "./model.js";
import { crore } from "./format.js";
import { profitOf } from "./state.js";

/**
 * Greedy allocation: start at the lower bounds, then hand out the remaining
 * budget in small steps to whichever channel has the best marginal return.
 * Works because every response curve is concave.
 * B, lo, hi, and the result are weekly spend in ₹ lakh per channel.
 */
export function optimize(B, lo, hi) {
  const s = lo.slice();
  let rem = B - sum(lo);
  const d = 0.1;
  while (rem > 1e-9) {
    let best = -1,
      bg = -1;
    for (let i = 0; i < NC; i++) {
      if (s[i] >= hi[i] - 1e-9) continue;
      const st = Math.min(d, hi[i] - s[i], rem),
        g = (resp(i, s[i] + st) - resp(i, s[i])) / st;
      if (g > bg) {
        bg = g;
        best = i;
      }
    }
    if (best < 0) break;
    const st = Math.min(d, hi[best] - s[best], rem);
    s[best] += st;
    rem -= st;
  }
  return s;
}

/** Yearly outcome of a weekly allocation. */
export function scen(sp) {
  const pol = 52 * sum(sp.map((v, i) => resp(i, v)));
  return Object.assign({ sp, pol, spCr: crore(52 * sum(sp)) }, profitOf(52 * sum(sp), pol));
}
