import { fmt0, wkLabel, tiles } from "../format.js";
import { T, TR, sales, predT, ape, mape, mean } from "../model.js";
import { lineChart, legend } from "../charts.js";

export function renderMonitor() {
  tiles("t-mon", [
    [mape(0, TR).toFixed(1) + "%", "error on the 90 fitted weeks"],
    [mape(TR, T).toFixed(1) + "%", "error on the 14 held-out weeks"],
    [fmt0(mean(sales)), "average weekly policies"],
    ["104 weeks", "synthetic history"],
  ]);
  const xs = [...Array(T).keys()];
  const ser = [
    { name: "Actual", color: "var(--ink)", values: sales, w: 2 },
    { name: "Predicted", color: "var(--accent)", values: predT.map((v) => Math.round(v)), w: 2, dash: true },
  ];
  legend("lg-mon", ser);
  lineChart("ch-mon", {
    xs,
    height: 270,
    xFmt: wkLabel,
    yFmt: (v) => fmt0(v),
    label: "Actual and predicted weekly policies",
    series: ser,
    shade: [TR, T],
  });
  lineChart("ch-err", {
    xs,
    height: 180,
    xFmt: wkLabel,
    yFmt: (v) => v.toFixed(0) + "%",
    label: "Percentage prediction error by week",
    yMin: 0,
    series: [{ name: "Error", color: "var(--c2)", values: sales.map((_, t) => ape(t)) }],
    shade: [TR, T],
  });
}
