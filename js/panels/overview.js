import { $, fmt0, fmt1, pct, crore, tiles } from "../format.js";
import { CH, L0, feat, mA, price, comp, sales, incr, spend52, sum, mean } from "../model.js";
import { profitOf } from "../state.js";

export function renderOverview() {
  const act = sum(sales.slice(L0)),
    inc = sum(incr),
    sp = sum(spend52);
  const p = profitOf(sp, inc);
  tiles("t-exec", [
    [fmt0(act), "new policies, last 52 weeks"],
    [fmt1(crore(sp)), "marketing spend, ₹ crore"],
    [fmt0(inc), "estimated incremental policies"],
    [fmt0((inc / act) * 100) + "%", "of policies driven by marketing"],
    [pct(p.romi), "overall ROMI"],
    ["₹" + fmt0((sp * 1e5) / inc), "cost per incremental policy"],
  ]);
  const seasonal = mean(
    feat.slice(L0).map((f) => mA[1] * f[1] + mA[2] * f[2] + mA[3] * f[3] + mA[4] * f[4])
  );
  const priceE = mA[5] * mean(price.slice(L0).map((v) => v - 100)),
    compE = mA[6] * mean(comp.slice(L0).map((v) => v - 1));
  const resid = mean(sales.slice(L0)) - (mA[0] + seasonal + priceE + compE + sum(incr) / 52);
  const rows = [
    ["Baseline", mA[0], "var(--muted)"],
    ["Season and festivals", seasonal, "var(--muted)"],
    ["Price changes", priceE, "var(--bad)"],
    ["Competitor activity", compE, "var(--bad)"],
  ]
    .concat(CH.map((c, i) => [c.n, incr[i] / 52, c.col]))
    .concat([["Unexplained", resid, "var(--line)"]]);
  const mx = Math.max(...rows.map((r) => Math.abs(r[1])));
  $("decomp").innerHTML = rows
    .map(
      (r) =>
        `<div class="brow"><span>${r[0]}</span><div class="track"><i style="width:${(Math.abs(r[1]) / mx) * 100}%;background:${r[2]}"></i></div><span class="num" style="text-align:right">${r[1] < 0 ? "−" : ""}${fmt0(Math.abs(r[1]))}</span></div>`
    )
    .join("");
}
