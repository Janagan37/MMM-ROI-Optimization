import { $, fmt0, fmt1, pct, crore, tiles } from "../format.js";
import { CH, incr, spend52, curW, resp, sum } from "../model.js";
import { state, profitOf } from "../state.js";

/** Return on the next ₹1 crore a year added to channel i, in percent. */
function marginalRomi(i) {
  const ds = 100 / 52,
    a = 52 * (resp(i, curW[i] + ds) - resp(i, curW[i]));
  return ((a * state.profit) / 1e7 - 1) * 100;
}

export function renderRoi() {
  const sp = sum(spend52),
    inc = sum(incr),
    p = profitOf(sp, inc);
  tiles("t-roi", [
    [fmt1(crore(sp)), "spend, ₹ crore"],
    [fmt0(inc), "incremental policies"],
    [fmt1(p.inc), "contribution profit, ₹ crore"],
    [pct(p.romi), "overall ROMI"],
  ]);
  const rows = CH.map((c, i) => ({
    c,
    sp: spend52[i],
    inc: incr[i],
    p: profitOf(spend52[i], incr[i]),
    mr: marginalRomi(i),
  })).sort((a, b) => b.p.romi - a.p.romi);
  $("roirows").innerHTML = rows
    .map((r) => {
      const k = r.mr > 25 ? ["good", "Room to grow"] : r.mr < 0 ? ["bad", "Past saturation"] : ["info", "Efficient"];
      return `<tr><td><span class="dot" style="background:${r.c.col}"></span>${r.c.n}</td><td class="r num">${fmt1(crore(r.sp))}</td><td class="r num">${fmt0(r.inc)}</td><td class="r num">${fmt0((r.sp * 1e5) / r.inc)}</td><td class="r num">${fmt1(r.p.inc)}</td><td class="r num ${r.p.romi >= 0 ? "up" : "down"}">${pct(r.p.romi)}</td><td class="r num ${r.mr >= 0 ? "up" : "down"}">${pct(r.mr)}</td><td><span class="pill ${k[0]}">${k[1]}</span></td></tr>`;
    })
    .join("");
}
