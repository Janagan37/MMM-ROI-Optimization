// What a person does on the pages. Each block checks one behaviour.
export default async function flows({ go, run, send, check, sleep, text }) {
  const theme = () => run("document.documentElement.dataset.theme");
  const choose = (selector, value) => run(`(() => { const s = ${selector}; Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set.call(s, ${JSON.stringify(value)}); s.dispatchEvent(new Event("change", { bubbles: true })); })()`);

  await go("overview");
  await run(`document.querySelector(".themebutton").click()`); await sleep(300);
  check("theme button switches", await theme() === "dark");
  await go("channels");
  check("theme survives reload", await theme() === "dark");
  await run("localStorage.clear()");

  await go("channels");
  await run(`document.querySelectorAll("button.sort")[0].click()`); await sleep(300);
  check("sorting by channel", await run(`document.querySelector("tbody th").textContent`) === "Affiliate marketing");
  await run(`window.saved = null; HTMLAnchorElement.prototype.click = function () { window.saved = this.download; }; [...document.querySelectorAll("button")].find(b => b.textContent === "Download CSV").click()`);
  check("CSV download", await run("window.saved") === "channels.csv");
  await choose(`document.querySelectorAll(".filters select")[3]`, "tv"); await sleep(2000);
  check("channel filter narrows the table", await run(`location.search.includes("channel=tv") && document.querySelector("tbody").rows.length === 1`));

  await go("overview");
  await run(`document.querySelector(".synthetic summary").click()`); await sleep(200);
  await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 }); await sleep(200);
  check("synthetic notice closes on Escape", !(await run(`document.querySelector(".synthetic").open`)));

  await go("overview", 390);
  await run(`document.querySelector(".menubutton").click()`); await sleep(300);
  await run(`document.querySelector('.menu a[href="/roi"]').click()`); await sleep(1200);
  check("phone menu navigates and closes", await run(`location.pathname === "/roi" && getComputedStyle(document.querySelector(".menu")).display === "none"`));

  await go("overview");
  check("six headline figures, each labelled and compared", await run(`document.querySelectorAll(".tile .how").length === 6 && document.querySelectorAll(".tile .change").length === 6`));
  check("what changed is written from the data", await run(`document.querySelectorAll(".insights li").length >= 3`));
  await run(`document.querySelector(".tile .how summary").click()`); await sleep(200);
  check("a figure explains itself", await run(`document.querySelector(".tile .how p").offsetHeight > 0`));
  check("data freshness is shown", (await text()).includes("Data to week of 14 Dec 2026"));

  await go("overview?start=2025-01-01&end=2025-12-31&channel=tv");
  check("chosen filters are summarised", await run(`document.querySelector(".showing").textContent`) === "Showing only: from Jan 2025 · to Dec 2025 · Television");
  await go("overview?start=2030-01-01");
  check("an empty selection says no data, not zero", (await text()).includes("No data for this selection") && !(await run(`!!document.querySelector(".tile")`)));

  await go("channels");
  check("offline channels say not applicable", await run(`[...document.querySelectorAll("tbody tr")].find(r => r.cells[0].textContent === "Television").textContent.includes("Not applicable")`));

  await go("recommendations");
  check("a losing increase is explained", (await text()).includes("total budget is fixed"));

  await go("");
  const readout = () => run(`document.querySelector(".demo .outcome").textContent`);
  const before = await readout();
  await run(`(() => { const r = document.querySelector(".demo input"); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(r, "150"); r.dispatchEvent(new Event("input", { bubbles: true })); })()`); await sleep(900);
  check("landing curve answers the slider", (await readout()) !== before && (await readout()).includes("compared with today"));

  await go("settings");
  await choose(`[...document.querySelectorAll("label")].find(l => l.firstChild.textContent.trim() === "Text size").querySelector("select")`, "125%"); await sleep(300);
  for (const page of ["overview", "budget"]) {
    await go(page);
    check(`extra large text: no sideways scroll on ${page}`, await run("document.documentElement.scrollWidth <= innerWidth"));
  }
  await run("localStorage.clear()");

  // Writes are captured here, not sent: the checks must not add entries to the real audit trail.
  const capture = () => run(`window.sent = []; const real = window.fetch; window.fetch = (url, o) => o?.method === "POST" && /decisions|reviews|experiments/.test(url) ? (window.sent.push([url, JSON.parse(o.body)]), Promise.resolve(new Response('{"saved":true}', { status: 200 }))) : real(url, o)`);
  const type = (selector, value) => run(`(() => { const i = ${selector}; Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(i, ${JSON.stringify(value)}); i.dispatchEvent(new Event("input", { bubbles: true })); })()`);
  const wait = async (expression) => { for (let i = 0; i < 80; i++) { if (await run(expression)) return true; await sleep(250); } return false; };

  await go("recommendations");
  await capture();
  await run(`document.querySelectorAll(".card details summary")[1].click()`); await sleep(200);
  const buttons = `[...document.querySelector(".card .sign").querySelectorAll("button")]`;
  check("a decision needs a name first", await run(`${buttons}.every(b => b.disabled)`));
  await type(`document.querySelector(".card .sign input")`, "Checker"); await sleep(200);
  await run(`${buttons}[0].click()`); await sleep(600);
  check("approve sends the decision", await run(`window.sent[0]?.[1].action === "approve" && window.sent[0][1].name === "Checker"`));

  await go("budget");
  check("three scenarios and sensitivity", await wait(`["Conservative", "Balanced", "Growth-focused", "If returns are higher or lower"].every(t => document.body.innerText.includes(t))`));
  const tvNow = () => run(`[...document.querySelectorAll(".card table")][0].tBodies[0].innerText`);
  await run(`document.querySelector(".limits").parentElement.open = true`);
  await type(`[...document.querySelectorAll(".limits fieldset")].find(f => f.querySelector("legend").textContent === "Television").querySelectorAll("input")[1]`, "100");
  check("a channel maximum is obeyed", await wait(`[...document.querySelectorAll("tbody tr")].some(r => r.cells[0].textContent === "Television" && r.textContent.includes("100.0"))`), await tvNow());
  await type(`[...document.querySelectorAll(".limits fieldset")].find(f => f.querySelector("legend").textContent === "Television").querySelectorAll("input")[0]`, "500");
  check("impossible limits are explained", await wait(`document.querySelector(".error")?.innerText.includes("minimum is above")`));

  await go("products");
  await type(`document.querySelector("input.find")`, "young"); await sleep(400);
  check("product search", await run(`document.querySelector("tbody").rows.length === 1`));

  await go("retention");
  check("risk segments and priority list", await wait(`document.body.innerText.includes("whom to contact first") && !!document.querySelector(".pager")`));
  await run(`[...document.querySelectorAll(".pager button")][1].click()`); await sleep(300);
  check("pagination moves on", await run(`document.querySelector(".pager span").textContent.startsWith("Page 2")`));

  await go("competitors");
  const items = () => run(`document.querySelectorAll(".timeline ul li").length`);
  const all = await items();
  await choose(`document.querySelectorAll(".filters select")[0]`, "Care Health"); await sleep(400);
  check("competitor filter narrows the timeline", (await items()) > 0 && (await items()) < all);

  await go("channels");
  check("channel detail", await wait(`document.body.innerText.includes("Recommended action:")`));
  await go("data-quality");
  check("data checks listed", await run(`document.querySelector("tbody").rows.length >= 8`));
  await go("experiments?channel=meta");
  check("experiment form starts with the chosen channel", await run(`document.querySelector("select[name=channel_id]").value === "meta"`));
  await go("validation");
  check("periods and versions", await wait(`document.body.innerText.includes("Model version")`));

  await go("campaign");
  await type(`document.querySelector(".sign .full input")`, "I will promote Young Star to students"); await sleep(300);
  check("planner picks the product named in the text", await run(`document.querySelector(".sign select").selectedOptions[0].textContent === "Young Star"`));
  check("discontinued products are not offered", await run(`![...document.querySelector(".sign select").options].some(o => /Delite|True Value/.test(o.textContent))`));
  await run(`document.querySelector(".sign button[type=submit]").click()`);
  check("campaign plan appears", await wait(`["Suggestions", "When to run it", "Where", "How to split the budget", "This product so far", "What competitors publicise"].every(t => [...document.querySelectorAll(".card h2, .card h3")].some(h => h.textContent === t))`));
  await run(`[...document.querySelectorAll("button")].find((b) => b.textContent.startsWith("Write a summary")).click()`); await sleep(5000);
  check("stand-in summary is written and labelled", await run(`document.querySelector(".written")?.textContent.startsWith("What to do") && document.body.innerText.toLowerCase().includes("stand-in, not ai")`));
  await type(`document.querySelectorAll(".sign input[type=number]")[0]`, "900000"); await sleep(200);
  await run(`document.querySelector(".sign button[type=submit]").click()`);
  check("a budget too large is explained", await wait(`document.querySelector(".error")?.innerText.includes("at most")`));
}
