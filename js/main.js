import { $, fmt0 } from "./format.js";
import { NC } from "./model.js";
import { state, loadState, save } from "./state.js";
import { drawCharts } from "./charts.js";
import { renderOverview } from "./panels/overview.js";
import { renderChannels } from "./panels/channels.js";
import { renderRoi } from "./panels/roi.js";
import { renderExternal } from "./panels/external.js";
import { renderBudget, buildWhatIf } from "./panels/budget.js";
import { renderMonitor } from "./panels/monitor.js";
import { renderRoadmap } from "./panels/roadmap.js";

const TABS = [
  ["overview", "Overview"],
  ["channels", "Channels"],
  ["roi", "ROI"],
  ["external", "External factors"],
  ["budget", "Budget optimizer"],
  ["monitor", "Monitoring"],
  ["data", "Data"],
  ["method", "Method"],
  ["roadmap", "Roadmap"],
];
const isTab = (t) => TABS.some((x) => x[0] === t);

function setProfit(v, fromUser) {
  state.profit = v;
  document.querySelectorAll(".profit-in").forEach((e) => (e.value = v));
  document.querySelectorAll(".profit-out").forEach((e) => (e.textContent = "₹" + fmt0(v)));
  if (fromUser) {
    renderOverview();
    renderRoi();
    renderBudget();
    save();
  }
}

function show(tab, push) {
  if (!isTab(tab)) tab = "overview";
  state.tab = tab;
  document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("on", p.id === "p-" + tab));
  document
    .querySelectorAll("#tabbar button")
    .forEach((b) => b.setAttribute("aria-selected", String(b.dataset.t === tab)));
  if (push && location.hash !== "#" + tab) location.hash = tab;
  drawCharts();
  save();
}

function start() {
  loadState(NC);
  $("tabbar").innerHTML = TABS.map(
    (t) => `<button type="button" role="tab" data-t="${t[0]}" aria-selected="false">${t[1]}</button>`
  ).join("");
  $("tabbar").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (b) show(b.dataset.t, true);
  });
  document
    .querySelectorAll(".profit-in")
    .forEach((e) => e.addEventListener("input", (ev) => setProfit(parseFloat(ev.target.value), true)));
  setProfit(state.profit, false);
  $("in-bud").value = state.bud;
  $("in-flex").value = state.flex;
  $("in-bud").addEventListener("input", (e) => {
    state.bud = parseFloat(e.target.value);
    renderBudget();
    save();
  });
  $("in-flex").addEventListener("input", (e) => {
    state.flex = parseFloat(e.target.value);
    renderBudget();
    save();
  });
  renderOverview();
  renderChannels();
  renderRoi();
  renderExternal();
  renderRoadmap();
  renderMonitor();
  buildWhatIf();
  renderBudget();
  const h = location.hash.replace("#", "");
  show(isTab(h) ? h : state.tab, false);
  addEventListener("hashchange", () => show(location.hash.replace("#", ""), false));
  let tmr;
  addEventListener("resize", () => {
    clearTimeout(tmr);
    tmr = setTimeout(drawCharts, 120);
  });
}

start();
