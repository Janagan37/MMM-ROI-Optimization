"""Write a one-file summary dashboard that opens in a browser with no server.

    cd backend && python -m app.summary

It is a snapshot: run it again after the data or model changes.
"""
import json
from datetime import date

from fastapi.testclient import TestClient

from .analytics import roi
from .analytics.data import Filters, fetch, latest_run, names
from .config import ROOT
from .main import app

OUT = ROOT / "docs" / "reports" / "summary_dashboard.html"


def collect() -> dict:
    """Monthly totals, small enough to embed and filter in the browser."""
    run = latest_run()
    sales = fetch("fact_sales_weekly", Filters())
    marketing = fetch("fact_marketing_weekly", Filters())
    extra = fetch("fact_contribution", Filters(), run["run_id"])
    # Contribution per policy differs a little by region, the same way the app works it out.
    unit = {r: roi.unit_economics(Filters(region=r)).contribution_per_policy for r in sales.region_id.unique()}
    extra["contribution"] = [n * unit[r][p] for n, r, p in
                             zip(extra.incremental_policies, extra.region_id, extra.product_id)]
    month = lambda f: f.week_start.dt.strftime("%Y-%m")
    total = lambda f, keys, cols: (f.assign(month=month(f)).groupby(["month", *keys])[cols].sum()
                                   .round(3).reset_index().values.tolist())
    # A month with under four weeks of data is cut off, and would draw as a false fall.
    weeks = sales.drop_duplicates("week_start").pipe(month).value_counts()
    partial = weeks[weeks < 4].index
    advice = TestClient(app).get("/api/recommendations").json()
    return {
        "made": date.today().isoformat(),
        "regions": names("dim_region", "region_id"),
        "channels": names("dim_channel", "channel_id"),
        "products": names("dim_product", "product_id"),
        "partial": sorted(partial),
        "sales": total(sales, ["region_id", "product_id"], ["policies_issued"]),
        "spend": total(marketing, ["region_id", "product_id", "channel_id"], ["spend_lakh"]),
        "extra": total(extra, ["region_id", "product_id", "channel_id"], ["incremental_policies", "contribution"]),
        "advice": advice["items"],
        "gain": advice["yearly_net_gain"],
    }


def page(data: dict) -> str:
    # "<" is escaped so that no value can close the script tag
    return TEMPLATE.replace("__DATA__", json.dumps(data, separators=(",", ":")).replace("<", "\\u003c"))


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Marketing ROI summary (synthetic data)</title>
<style>
:root { --bg:#e9eff8; --surface:#fff; --text:#171a20; --muted:#414856; --grid:#d9dde4; --navy:#0f2a4a; --accent:#134f9b; --tint:#eaf2fd; --line:#bcd3f2; --s2:#c4500f; --good:#0b6b2b; --bad:#b3261e; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--text); font:16px/1.5 system-ui,sans-serif; }
header { background:var(--navy); color:#fff; padding:18px 24px; display:flex; flex-wrap:wrap; gap:16px; align-items:end; justify-content:space-between; }
h1 { margin:0; font-size:1.5rem; } header p { margin:4px 0 0; color:#c3d4ec; }
main { max-width:1300px; margin:0 auto; padding:16px 24px 48px; }
.controls { display:flex; flex-wrap:wrap; gap:12px; align-items:end; }
.controls label { display:flex; flex-direction:column; font-size:.85rem; font-weight:600; gap:4px; }
select, button { font:inherit; min-height:40px; padding:6px 12px; border-radius:6px; border:1px solid #6b7383; background:#fff; color:var(--text); }
button { cursor:pointer; }
.flag { background:#fff; border:1px solid #f2a600; border-left-width:5px; border-radius:8px; padding:10px 14px; }
.summary { font-size:1.15rem; }
.kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:14px; margin:14px 0; }
.kpi { background:var(--tint); border:1px solid var(--line); border-top:4px solid var(--accent); border-radius:10px; padding:12px 16px; }
.kpi span { display:block; font-weight:600; font-size:.9rem; } .kpi strong { display:block; font-size:1.9rem; color:var(--accent); } .kpi small { color:var(--muted); }
.up { color:var(--good); font-weight:600; } .down { color:var(--bad); font-weight:600; }
.row { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(480px,100%),1fr)); gap:0 16px; }
.card { background:var(--surface); border:1px solid var(--grid); border-radius:10px; margin:8px 0; padding:0 18px 14px; min-width:0; }
.card h2 { margin:0 -18px 12px; padding:10px 18px; font-size:1.1rem; color:var(--navy); background:var(--tint); border-bottom:1px solid var(--line); border-radius:9px 9px 0 0; }
.note { color:var(--muted); font-size:.9rem; }
svg { width:100%; height:auto; display:block; } svg text { font-size:13px; fill:var(--muted); }
.legend { display:flex; gap:18px; margin-bottom:6px; } .legend i { display:inline-block; width:14px; height:4px; margin-right:6px; vertical-align:middle; }
.scroll { overflow-x:auto; }
table { width:100%; border-collapse:collapse; font-variant-numeric:tabular-nums; }
th, td { padding:8px 10px; border-bottom:1px solid var(--grid); text-align:right; white-space:nowrap; }
th:first-child, td:first-child { text-align:left; white-space:normal; }
thead th { background:var(--tint); color:var(--navy); }
thead button { border:0; background:none; min-height:0; padding:0; font-weight:700; color:inherit; }
tbody tr:nth-child(even) { background:var(--bg); }
li { margin-bottom:8px; }
:focus-visible { outline:3px solid var(--accent); outline-offset:2px; }
header :focus-visible { outline-color:#fff; }
@media print { header { color:#000; background:#fff; } header p { color:#000; } .controls { display:none; } .card { break-inside:avoid; } body { background:#fff; } }
</style>
</head>
<body>
<header>
  <div><h1>Marketing ROI summary</h1><p>Star Health prototype · snapshot made <span id="made"></span></p></div>
  <div class="controls">
    <label style="color:#fff">Region<select id="region"></select></label>
    <label style="color:#fff">Policy<select id="product"></select></label>
    <label style="color:#fff">Year<select id="year"></select></label>
    <button type="button" id="print">Print or save as PDF</button>
  </div>
</header>
<main>
  <p class="flag"><strong>Synthetic data.</strong> Sales, spend and returns are generated for method testing. None of it is Star Health data, and no decision should rest on it.</p>
  <p class="summary" id="summary" role="status"></p>
  <section class="kpis" id="kpis" aria-label="Headline numbers"></section>
  <div class="row">
    <section class="card"><h2>Policies sold each month</h2><div class="legend"><span><i style="background:var(--accent)"></i>All policies sold</span><span><i style="background:var(--s2)"></i>Added by marketing</span></div><div id="trend"></div><p class="note">Whole months only. A month holds four or five weeks, so part of the rise and fall is the calendar.</p></section>
    <section class="card"><h2>Extra policies by channel</h2><div id="channels"></div><p class="note">The figure after each bar is ROMI. Modelled estimates.</p></section>
  </div>
  <section class="card"><h2>Policies compared</h2><div class="scroll"><table id="table"></table></div><p class="note">Select a column title to sort. Contribution uses an assumed margin; commissions are not counted as media spend.</p></section>
  <section class="card"><h2>Recommended budget changes</h2><ol id="advice"></ol><p class="note" id="advicenote"></p></section>
</main>
<script>
const D = __DATA__;
const $ = (id) => document.getElementById(id);
const nf = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });
const short = new Intl.NumberFormat("en-IN", { notation: "compact", maximumFractionDigits: 1 });
const crore = (rupees) => "₹" + (rupees / 1e7).toLocaleString("en-IN", { maximumFractionDigits: 1 }) + " cr";
const signed = (v) => (v === null ? "n/a" : (v > 0 ? "+" : "") + Math.round(v * 100) + "%");
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const monthName = (m) => new Date(m + "-01T00:00:00").toLocaleString("en-GB", { month: "short", year: "2-digit" });

function options(id, entries, all) {
  $(id).innerHTML = `<option value="">${all}</option>` + entries.map(([v, n]) => `<option value="${esc(v)}">${esc(n)}</option>`).join("");
}
options("region", Object.entries(D.regions), "All regions");
const sold = new Set(D.sales.map((r) => r[2]));
options("product", Object.entries(D.products).filter(([id]) => sold.has(id)), "All policies");
const years = [...new Set(D.sales.filter((r) => !D.partial.includes(r[0])).map((r) => r[0].slice(0, 4)))].sort();
options("year", years.map((y) => [y, y]), "All years");
$("made").textContent = D.made;

const months = [...new Set(D.sales.map((r) => r[0]))].sort();
const period = `${monthName(months[0])} to ${monthName(months.at(-1))}`;

/* Rows are [month, region, product, ...]. */
function pick(rows, year, region, product) {
  return rows.filter((r) => (!year || r[0].startsWith(year)) && (!region || r[1] === region) && (!product || r[2] === product));
}
const sum = (rows, i) => rows.reduce((a, r) => a + r[i], 0);

function totals(year, region, product) {
  const policies = sum(pick(D.sales, year, region, product), 3);
  const spend = sum(pick(D.spend, year, region, product), 4) * 1e5;
  const e = pick(D.extra, year, region, product);
  const extra = sum(e, 4), contribution = sum(e, 5);
  return { policies, spend, extra, romi: spend ? contribution / spend - 1 : null };
}

function change(now, before, year) {
  if (!before) return year ? "no earlier year to compare" : period;
  const v = now / before - 1;
  return `<span class="${v >= 0 ? "up" : "down"}">${v >= 0 ? "▲" : "▼"} ${Math.abs(v * 100).toFixed(1)}%</span> against ${year - 1}`;
}

function kpis(now, before, year) {
  const cards = [
    ["Policies sold", nf.format(now.policies), change(now.policies, before?.policies, year)],
    ["Added by marketing", nf.format(now.extra), change(now.extra, before?.extra, year)],
    ["Media spend", crore(now.spend), change(now.spend, before?.spend, year)],
    ["ROMI", signed(now.romi), before ? `${year - 1}: ${signed(before.romi)}` : "return on marketing money"],
  ];
  $("kpis").innerHTML = cards.map(([l, v, s]) => `<div class="kpi"><span>${l}</span><strong>${v}</strong><small>${s}</small></div>`).join("");
}

function trend(year, region, product) {
  const monthly = (rows, i) => rows.reduce((m, r) => m.set(r[0], (m.get(r[0]) ?? 0) + r[i]), new Map());
  const all = monthly(pick(D.sales, year, region, product), 3);
  const added = monthly(pick(D.extra, year, region, product), 4);
  const months = [...all.keys()].filter((m) => !D.partial.includes(m)).sort();
  if (!months.length) { $("trend").textContent = "No sales for this selection."; return; }
  const W = 640, H = 300, L = 56, B = 28;
  const max = Math.max(...months.map((m) => all.get(m))) * 1.08 || 1;
  const x = (i) => L + (i * (W - L - 24)) / Math.max(months.length - 1, 1);
  const y = (v) => 8 + (H - B - 8) * (1 - v / max);
  const line = (map, colour) => `<polyline fill="none" stroke="${colour}" stroke-width="2.5" points="${months.map((m, i) => `${x(i)},${y(map.get(m) ?? 0)}`).join(" ")}"/>`
    + months.map((m, i) => `<circle cx="${x(i)}" cy="${y(map.get(m) ?? 0)}" r="3.5" fill="${colour}"><title>${monthName(m)}: ${nf.format(map.get(m) ?? 0)}</title></circle>`).join("");
  const grid = [0, 0.25, 0.5, 0.75, 1].map((f) => `<line x1="${L}" x2="${W}" y1="${y(f * max)}" y2="${y(f * max)}" stroke="#d9dde4"/><text x="${L - 8}" y="${y(f * max) + 4}" text-anchor="end">${short.format(f * max)}</text>`).join("");
  const step = Math.ceil(months.length / 7);
  const labels = months.map((m, i) => (i % step ? "" : `<text x="${x(i)}" y="${H - 8}" text-anchor="middle">${monthName(m)}</text>`)).join("");
  $("trend").innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Monthly policies sold and added by marketing">${grid}${line(all, "#134f9b")}${line(added, "#c4500f")}${labels}</svg>`;
}

function channels(year, region, product) {
  const s = pick(D.spend, year, region, product), e = pick(D.extra, year, region, product);
  const rows = Object.entries(D.channels).map(([id, name]) => {
    const spend = sum(s.filter((r) => r[3] === id), 4) * 1e5;
    const mine = e.filter((r) => r[3] === id);
    return { name, extra: sum(mine, 4), romi: spend ? sum(mine, 5) / spend - 1 : null };
  }).filter((r) => r.extra > 0 || r.romi !== null).sort((a, b) => b.extra - a.extra);
  if (!rows.length) { $("channels").textContent = "No advertising for this selection."; return; }
  const W = 640, step = 28, max = Math.max(...rows.map((r) => r.extra)) || 1;
  $("channels").innerHTML = `<svg viewBox="0 0 ${W} ${rows.length * step}" role="img" aria-label="Extra policies and return by channel">` + rows.map((r, i) => {
    const w = (r.extra / max) * 320, top = i * step;
    return `<text x="160" y="${top + 18}" text-anchor="end">${esc(r.name)}</text><rect x="170" y="${top + 5}" width="${w}" height="18" rx="4" fill="#134f9b"/>`
      + `<text x="${178 + w}" y="${top + 18}">${short.format(r.extra)} · <tspan fill="${r.romi < 0 ? "#b3261e" : "#0b6b2b"}">${signed(r.romi)}</tspan></text>`;
  }).join("") + "</svg>";
}

let sort = { key: "policies", down: true };
function table(year, region, product) {
  const cols = [["name", "Policy", String], ["policies", "Sold", nf.format], ["spend", "Media spend", crore], ["extra", "Added by marketing", nf.format], ["romi", "ROMI", signed]];
  const rows = Object.entries(D.products).filter(([id]) => sold.has(id) && (!product || id === product))
    .map(([id, name]) => ({ name, ...totals(year, region, id) }));
  rows.sort((a, b) => (a[sort.key] > b[sort.key] ? 1 : a[sort.key] < b[sort.key] ? -1 : 0) * (sort.down ? -1 : 1));
  $("table").innerHTML = "<thead><tr>" + cols.map(([k, label]) => `<th scope="col" aria-sort="${sort.key === k ? (sort.down ? "descending" : "ascending") : "none"}"><button type="button" data-key="${k}">${label}${sort.key === k ? (sort.down ? " ▼" : " ▲") : ""}</button></th>`).join("") + "</tr></thead><tbody>"
    + rows.map((r) => "<tr>" + cols.map(([k, , f]) => `<td${k === "romi" && r.romi !== null ? ` class="${r.romi < 0 ? "down" : "up"}"` : ""}>${esc(f(r[k]))}</td>`).join("") + "</tr>").join("") + "</tbody>";
}

function render() {
  const region = $("region").value, product = $("product").value, year = $("year").value;
  const now = totals(year, region, product);
  const before = year && years.includes(String(year - 1)) ? totals(String(year - 1), region, product) : null;
  const share = now.policies ? Math.round((now.extra / now.policies) * 100) : 0;
  const where = region ? `in the ${D.regions[region]} region` : "across all regions";
  $("summary").textContent = `${product ? D.products[product] : "All policies"} ${where}, ${year || "all years"}: ${nf.format(now.policies)} policies sold, of which about ${share}% are estimated to come from marketing. ${crore(now.spend)} of media spend returned ${signed(now.romi)}.`;
  kpis(now, before, year);
  trend(year, region, product);
  channels(year, region, product);
  table(year, region, product);
}

["region", "product", "year"].forEach((id) => $(id).addEventListener("change", render));
$("table").addEventListener("click", (e) => {
  const key = e.target.closest("button")?.dataset.key;
  if (!key) return;
  sort = { key, down: sort.key === key ? !sort.down : true };
  render();
  $("table").querySelector(`button[data-key="${key}"]`).focus();
});
$("print").addEventListener("click", () => window.print());
$("advice").innerHTML = D.advice.map((a) => `<li><strong>${esc(a.title)}</strong>. ${esc(a.why)} <span class="note">Confidence: ${esc(a.confidence)}. Next step: ${esc(a.next_step)}</span></li>`).join("");
$("advicenote").textContent = `National figures at today's total budget with a ±30% limit per channel; the filters above do not change them. Estimated yearly gain: ${crore(D.gain)}.`;
render();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page(collect()), encoding="utf-8")
    print("wrote", OUT)
