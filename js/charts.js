import { $ } from "./format.js";

const charts = [];

function niceStep(r) {
  const p = Math.pow(10, Math.floor(Math.log10(r))),
    f = r / p;
  return (f <= 1.5 ? 1 : f <= 3 ? 2 : f <= 7 ? 5 : 10) * p;
}

/** Register a responsive SVG line chart; it is (re)drawn by drawCharts(). */
export function lineChart(id, o) {
  charts.push(() => {
    const el = $(id),
      W = Math.floor(el.clientWidth);
    if (!W) return; // hidden panel
    const H = o.height || 250,
      m = { l: o.ml || 54, r: 12, t: 12, b: 28 },
      xs = o.xs,
      n = xs.length;
    let lo = o.yMin != null ? o.yMin : Infinity,
      hi = -Infinity;
    o.series.forEach((s) =>
      s.values.forEach((v) => {
        if (o.yMin == null && v < lo) lo = v;
        if (v > hi) hi = v;
      })
    );
    const st = niceStep((hi - lo) / 4 || 1);
    lo = Math.floor(lo / st) * st;
    hi = Math.ceil(hi / st) * st;
    if (hi === lo) hi = lo + st;
    const sx = (i) => m.l + ((xs[i] - xs[0]) / (xs[n - 1] - xs[0])) * (W - m.l - m.r),
      sy = (v) => H - m.b - ((v - lo) / (hi - lo)) * (H - m.t - m.b);
    let g = "";
    for (let v = lo; v <= hi + st / 2; v += st) {
      g += `<line x1="${m.l}" x2="${W - m.r}" y1="${sy(v)}" y2="${sy(v)}" stroke="var(--line)"/><text x="${m.l - 6}" y="${sy(v) + 4}" text-anchor="end" font-size="12" fill="var(--muted)">${o.yFmt(v)}</text>`;
    }
    for (let k = 0; k < 5; k++) {
      const i = Math.round((k * (n - 1)) / 4);
      g += `<text x="${sx(i)}" y="${H - 8}" text-anchor="${k === 0 ? "start" : k === 4 ? "end" : "middle"}" font-size="12" fill="var(--muted)">${o.xFmt(xs[i])}</text>`;
    }
    let sh = "";
    if (o.shade) {
      const a = sx(o.shade[0]),
        b = sx(n - 1);
      sh = `<rect x="${a}" y="${m.t}" width="${b - a}" height="${H - m.t - m.b}" fill="var(--info-soft)" opacity=".7"/>`;
    }
    let vl = "";
    if (o.vline != null) {
      const i = o.vline;
      vl = `<line x1="${sx(i)}" x2="${sx(i)}" y1="${m.t}" y2="${H - m.b}" stroke="var(--muted)" stroke-dasharray="4 4"/>`;
    }
    const zero =
      lo < 0 && hi > 0
        ? `<line x1="${m.l}" x2="${W - m.r}" y1="${sy(0)}" y2="${sy(0)}" stroke="var(--muted)" opacity=".6"/>`
        : "";
    let paths = "";
    o.series.forEach((s) => {
      paths += `<polyline fill="none" stroke="${s.color}" stroke-width="${s.w || 2}" ${s.dash ? 'stroke-dasharray="5 4"' : ""} points="${s.values.map((v, i) => sx(i).toFixed(1) + "," + sy(v).toFixed(1)).join(" ")}"/>`;
    });
    el.innerHTML = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${o.label}">${sh}${g}${zero}${vl}${paths}<line id="${id}-cur" y1="${m.t}" y2="${H - m.b}" stroke="var(--ink)" opacity="0"/><rect x="${m.l}" y="${m.t}" width="${W - m.l - m.r}" height="${H - m.t - m.b}" fill="transparent"/></svg><div class="readout" id="${id}-ro">&nbsp;</div>`;
    const svg = el.querySelector("svg"),
      cur = $(id + "-cur"),
      ro = $(id + "-ro");
    const mv = (e) => {
      const r = svg.getBoundingClientRect();
      const i = Math.max(
        0,
        Math.min(n - 1, Math.round(((e.clientX - r.left - m.l) / (W - m.l - m.r)) * (n - 1)))
      );
      cur.setAttribute("x1", sx(i));
      cur.setAttribute("x2", sx(i));
      cur.setAttribute("opacity", ".5");
      ro.textContent =
        o.xFmt(xs[i]) + "  " + o.series.map((s) => s.name + " " + o.yFmt(s.values[i])).join("  ·  ");
    };
    svg.addEventListener("pointermove", mv);
    svg.addEventListener("pointerdown", mv);
  });
}

export function legend(id, items) {
  $(id).innerHTML = items
    .map((s) => `<span><span class="dot" style="background:${s.color}"></span>${s.name}</span>`)
    .join("");
}

export function drawCharts() {
  charts.forEach((f) => f());
}
