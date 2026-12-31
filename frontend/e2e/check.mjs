// Page checks in a real browser, with no test library: every page, two sizes, both themes.
// Needs the API and `npm run dev` running, and Google Chrome or Chromium.  Run: node e2e/check.mjs
import { spawn } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const BASE = process.env.BASE_URL ?? "http://localhost:5173";
const PORT = 9347;
const profile = mkdtempSync(join(tmpdir(), "planner-check-"));
const chrome = spawn(process.env.CHROME ?? "google-chrome", ["--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let target;
for (let i = 0; i < 50 && !target; i++) {
  await sleep(200);
  try { target = (await (await fetch(`http://127.0.0.1:${PORT}/json`)).json()).find((t) => t.type === "page"); } catch { /* not up yet */ }
}
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));
let id = 0;
const waiting = new Map();
const errors = [];
ws.onmessage = ({ data }) => {
  const m = JSON.parse(data);
  if (m.id) waiting.get(m.id)(m);
  if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text);
  if (m.method === "Runtime.consoleAPICalled" && m.params.type === "error") errors.push(m.params.args.map((a) => a.value ?? a.description).join(" "));
};
const send = (method, params = {}) => new Promise((r) => { waiting.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
const run = async (expression) => {
  const reply = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
  const problem = reply.error?.message ?? reply.result.exceptionDetails?.exception?.description;
  if (problem) console.log("  (check script error)", problem.split("\n")[0], "in:", expression.slice(0, 110));
  return reply.result?.result?.value;
};
await send("Page.enable");
await send("Runtime.enable");

let failed = 0, passed = 0;
const check = (name, ok, detail = "") => {
  if (ok) passed++;
  else { failed++; console.log("FAIL", name, detail); }
};
async function go(path, width = 1280, theme = "light") {
  await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: theme }] });
  await send("Emulation.setDeviceMetricsOverride", { width, height: 900, deviceScaleFactor: 1, mobile: width < 800 });
  await send("Page.navigate", { url: `${BASE}/${path}` });
  for (let i = 0; i < 60; i++) {
    await sleep(250);
    if (await run(`!!document.querySelector("h1") && !document.querySelector(".loading") && !document.body.innerText.includes("Loading the model")`)) break;
  }
  await sleep(700);
}
const text = () => run("document.body.innerText");

const PAGES = ["", "overview", "products", "channels", "roi", "competitors", "external", "trends", "retention",
  "budget", "campaign", "recommendations", "experiments", "validation", "data-quality", "activity", "policy", "policy?id=YOUNG", "settings",
  "overview?start=2025-01-01&end=2025-12-31", "overview?channel=tv&region=S"];

for (const [width, theme] of [[1280, "light"], [1280, "dark"], [390, "light"]]) {
  for (const page of PAGES) {
    errors.length = 0;
    await go(page, width, theme);
    const where = `/${page} ${width} ${theme}`;
    const body = await text();
    check(`${where}: has a heading`, await run(`!!document.querySelector("h1")`));
    check(`${where}: no error box`, !(await run(`document.querySelector(".error")?.innerText`)), await run(`document.querySelector(".error")?.innerText`));
    check(`${where}: no sideways scroll`, await run("document.documentElement.scrollWidth <= innerWidth"));
    const bad = body.match(/\bNaN\b|\bundefined\b|\[object |-0%|Infinity/);
    check(`${where}: no broken values`, !bad, bad?.[0]);
    check(`${where}: no script errors`, errors.length === 0, errors[0]);
  }
}

await run("localStorage.clear()");
const flows = (await import("./flows.mjs")).default;
await flows({ go, run, send, check, sleep, text });

console.log(`${passed} passed, ${failed} failed`);
chrome.kill();
rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
process.exit(failed ? 1 : 0);
