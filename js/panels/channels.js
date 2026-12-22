import { $, fmt0 } from "../format.js";
import { CH, incr, curW, cFit, resp, sum } from "../model.js";
import { lineChart, legend } from "../charts.js";

export function renderChannels() {
  const tot = sum(incr),
    mx = Math.max(...incr);
  $("contrib").innerHTML = CH.map(
    (c, i) =>
      `<div class="brow"><span><span class="dot" style="background:${c.col}"></span>${c.n}</span><div class="track"><i style="width:${(incr[i] / mx) * 100}%;background:${c.col}"></i></div><span class="num" style="text-align:right">${fmt0(incr[i])} · ${((incr[i] / tot) * 100).toFixed(0)}%</span></div>`
  ).join("");
  $("satrows").innerHTML = CH.map((c, i) => {
    const s = 1 - Math.exp(-(curW[i] / (1 - c.thF)) / cFit[i]);
    const hl = Math.log(0.5) / Math.log(c.thF);
    return `<tr><td><span class="dot" style="background:${c.col}"></span>${c.n}</td><td class="r num">${(s * 100).toFixed(0)}%</td><td class="r num">${hl.toFixed(1)} wk</td></tr>`;
  }).join("");
  legend("lg-resp", CH.map((c) => ({ name: c.n, color: c.col })));
  const xs = [];
  for (let k = 0; k <= 25; k++) xs.push(k * 10);
  lineChart("ch-resp", {
    xs,
    height: 280,
    xFmt: (v) => v + "%",
    yFmt: (v) => fmt0(v),
    label: "Response curves by channel",
    vline: 10,
    series: CH.map((c, i) => ({
      name: c.n,
      color: c.col,
      values: xs.map((x) => resp(i, (curW[i] * x) / 100)),
    })),
  });
}
