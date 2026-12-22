import { $, fmt0, wkLabel } from "../format.js";
import { T, feat, mA } from "../model.js";
import { lineChart, legend } from "../charts.js";

export function renderExternal() {
  const ser = [
    {
      name: "Season and festivals",
      color: "var(--c1)",
      values: feat.map((f) => mA[1] * f[1] + mA[2] * f[2] + mA[3] * f[3] + mA[4] * f[4]),
    },
    { name: "Price", color: "var(--c2)", values: feat.map((f) => mA[5] * f[5]) },
    { name: "Competitor activity", color: "var(--c3)", values: feat.map((f) => mA[6] * f[6]) },
  ];
  legend("lg-ext", ser);
  lineChart("ch-ext", {
    xs: [...Array(T).keys()],
    height: 260,
    xFmt: wkLabel,
    yFmt: (v) => fmt0(v),
    label: "Weekly effect of external factors",
    series: ser,
  });
  const peak = ser[0].values.reduce((b, v, t) => (v > ser[0].values[b] ? t : b), 0);
  $("extrows").innerHTML = [
    [
      "Season and festivals",
      "Swings the weekly total by " +
        fmt0(Math.max(...ser[0].values) - Math.min(...ser[0].values)) +
        " policies from low to high, peaking around " +
        wkLabel(peak) +
        ". The model includes the January to March tax-saving flag and a festive-season flag.",
    ],
    [
      "Price",
      "The synthetic premium revision raised the price index from 100 to 108. The model estimates " +
        fmt0(mA[5] * 8) +
        " policies a week from it.",
    ],
    [
      "Competitor activity",
      "A competitor activity index 1.0 above its norm changes weekly policies by about " +
        fmt0(mA[6]) +
        ". In real data this is a proxy built from ad library activity, not spend.",
    ],
  ]
    .map((r) => `<tr><td><b>${r[0]}</b></td><td>${r[1]}</td></tr>`)
    .join("");
}
