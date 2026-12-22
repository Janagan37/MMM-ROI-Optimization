import { $, fmt0, fmt1, pct, crore, tiles } from "../format.js";
import { CH, curW, resp, sum } from "../model.js";
import { state, save } from "../state.js";
import { optimize, scen } from "../optimizer.js";

let rec = null,
  curS = null;

export function renderBudget() {
  const f = state.flex / 100,
    curTot = sum(curW),
    B0 = (curTot * state.bud) / 100;
  const lo = curW.map((v) => v * (1 - f)),
    hi = curW.map((v) => v * (1 + f));
  const B = Math.min(Math.max(B0, sum(lo)), sum(hi));
  $("o-bud").textContent = state.bud + "%" + (Math.abs(B - B0) > 1e-6 ? " (limited by channel range)" : "");
  $("o-flex").textContent = "±" + state.flex + "%";
  rec = scen(optimize(B, lo, hi));
  curS = scen(curW);
  const dP = rec.pol - curS.pol,
    dProfit = rec.net - curS.net;
  tiles("t-bud", [
    [fmt0(rec.pol), "incremental policies a year"],
    [(dP >= 0 ? "+" : "−") + fmt0(Math.abs(dP)), "policies vs today"],
    [fmt1(rec.net), "profit after marketing, ₹ crore"],
    [(dProfit >= 0 ? "+" : "−") + fmt1(Math.abs(dProfit)), "profit vs today, ₹ crore"],
    [pct(rec.romi), "ROMI"],
  ]);
  $("budrows").innerHTML = CH.map((c, i) => {
    const a = crore(curW[i] * 52),
      b = crore(rec.sp[i] * 52),
      pa = 52 * resp(i, curW[i]),
      pb = 52 * resp(i, rec.sp[i]);
    const ch = a > 0 ? ((b - a) / a) * 100 : 0;
    return `<tr><td><span class="dot" style="background:${c.col}"></span>${c.n}</td><td class="r num">${fmt1(a)}</td><td class="r num">${fmt1(b)}</td><td class="r num ${ch >= 0 ? "up" : "down"}">${(ch >= 0 ? "+" : "−") + Math.abs(ch).toFixed(0)}%</td><td class="r num">${fmt0(pb)}</td><td class="r num ${pb >= pa ? "up" : "down"}">${(pb >= pa ? "+" : "−") + fmt0(Math.abs(pb - pa))}</td></tr>`;
  }).join("");
  renderScenarios();
}

export function buildWhatIf() {
  $("wi").innerHTML = CH.map(
    (c, i) =>
      `<div class="wi"><label for="wi-${i}"><span class="dot" style="background:${c.col}"></span>${c.n}</label><input id="wi-${i}" type="range" min="0" max="${(crore(curW[i] * 52) * 2.5).toFixed(1)}" step="0.1"><output id="wo-${i}"></output></div>`
  ).join("");
  CH.forEach((c, i) =>
    $("wi-" + i).addEventListener("input", (e) => {
      state.wi[i] = (parseFloat(e.target.value) / 52) * 100;
      renderScenarios();
      save();
    })
  );
  $("wi-rec").addEventListener("click", () => {
    state.wi = rec.sp.slice();
    renderScenarios();
    save();
  });
  $("wi-cur").addEventListener("click", () => {
    state.wi = curW.slice();
    renderScenarios();
    save();
  });
}

function renderScenarios() {
  if (!state.wi) state.wi = curW.slice();
  CH.forEach((c, i) => {
    $("wi-" + i).value = crore(state.wi[i] * 52).toFixed(1);
    $("wo-" + i).textContent = fmt1(crore(state.wi[i] * 52)) + " cr";
  });
  const w = scen(state.wi);
  $("scen").innerHTML = [
    ["Today", curS],
    ["Recommended", rec],
    ["Your what-if", w],
  ]
    .map(
      ([n, s]) =>
        `<tr><td><b>${n}</b></td><td class="r num">${fmt1(s.spCr)}</td><td class="r num">${fmt0(s.pol)}</td><td class="r num ${s.net >= 0 ? "up" : "down"}">${fmt1(s.net)}</td><td class="r num">${pct(s.romi)}</td></tr>`
    )
    .join("");
}
