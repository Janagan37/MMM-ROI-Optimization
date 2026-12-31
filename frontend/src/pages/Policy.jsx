import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Card, Load, Page, Table, Tiles } from "../components/ui.jsx";
import { Bars, Lines } from "../components/charts.jsx";
import { SeasonReport } from "./External.jsx";
import { crore, day, dec, lakhToCrore, monthLabel, num, pct, rupees, signed, wholeMonths } from "../format.js";

/** A search box that opens one policy's history. */
export function PolicySearch({ products }) {
  const [text, setText] = useState("");
  const [matches, setMatches] = useState(null);
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const link = (id) => {
    const region = params.get("region");
    return `/policy?id=${id}${region ? `&region=${region}` : ""}`;
  };
  const search = (e) => {
    e.preventDefault();
    const wanted = text.trim().toLowerCase();
    if (!wanted) return;
    const exact = products.filter((p) => p.name.toLowerCase() === wanted);
    const found = exact.length ? exact : products.filter((p) => p.name.toLowerCase().includes(wanted));
    if (found.length === 1) navigate(link(found[0].id));
    else setMatches(found);
  };
  return (
    <form className="search" role="search" onSubmit={search}>
      <label><span className="hidden">Search a product</span>
        <input type="search" list="policy-names" value={text} placeholder="Search a product, e.g. Young Star"
          onChange={(e) => { setText(e.target.value); setMatches(null); }} />
      </label>
      <datalist id="policy-names">{products.map((p) => <option key={p.id} value={p.name} />)}</datalist>
      <button type="submit">Search</button>
      {matches && (
        <p role="status" className="note">
          {matches.length ? "Which one? " : "No product has that name."}
          {matches.map((p) => <span key={p.id}><Link to={link(p.id)}>{p.name}</Link>{" "}</span>)}
        </p>
      )}
    </form>
  );
}

function History({ id, meta, query }) {
  const scoped = (path) => `${path}?${query ? `${query}&` : ""}product=${id}`;
  const channel = (c) => meta.channels.find((m) => m.id === c)?.name ?? c;
  const region = (r) => meta.regions.find((m) => m.id === r)?.name ?? r;
  const name = meta.products.find((p) => p.id === id).name;
  return (
    <Load path={scoped("products")}>
      {(d) => {
        const info = d.catalogue.find((p) => p.product_id === id) ?? {};
        const row = d.products.find((p) => p.product_id === id);
        if (!row) {
          return (
            <Card title={name}>
              <p>There are no sales for this product in the data{info.status ? ` (status: ${info.status})` : ""}.</p>
              {info.note && <p className="note">{info.note}</p>}
            </Card>
          );
        }
        return (
          <>
            <Card title={`${name}: summary`} note={`Public note: ${info.note || "none recorded"}. Names and status come from public search results and are not verified. All figures are synthetic.`}>
              <p>For: {info.segment}. Status: {info.status}.</p>
              <Tiles items={[
                ["Policies sold", num(row.policies), `data to ${day(meta.date_max)}`],
                ["Media spend", lakhToCrore(row.spend_lakh), "advertising, not commissions"],
                ["Extra from marketing", num(row.incremental_policies), "modelled"],
                ["ROMI", signed(row.romi), "margin is an assumption"],
                ["Contribution per policy", rupees(row.contribution_per_policy), "after commission"],
                ["Demand growth", signed(row.growth), "last 52 weeks against the 52 before"],
              ]} />
            </Card>
            <Load path={scoped("policy-history")}>
              {({ monthly, promotions }) => {
                const months = wholeMonths(monthly, meta);
                return (
                  <>
                    <Card title="Timeline: policies sold each month" note="The table lists what else was happening each month. It does not show that it caused a change. Incomplete first and last months are left out.">
                      <Lines data={months} x="month" series={[{ key: "policies", name: "Policies sold", color: "var(--s1)" }]} />
                      <Table fold rows={months} columns={[
                        { key: "month", label: "Month", format: monthLabel },
                        { key: "policies", label: "Policies sold", num: true, format: num },
                        { key: "spend_lakh", label: "Spend (₹ lakh)", num: true, format: (v) => dec(v, 1) },
                        { key: "extra_policies", label: "Extra from marketing", num: true, format: num },
                        { key: "events", label: "What was happening", wide: true },
                      ]} />
                    </Card>
                    <Card title="Promotions: each quarter, by channel" note="Newest first. Leads and applications are totals, not one customer's journey. Extra policies are the model's channel estimate shared by spend.">
                      <Table rows={[...promotions].reverse()} columns={[
                        { key: "quarter", label: "Quarter" },
                        { key: "channel_id", label: "Channel", format: channel },
                        { key: "spend_lakh", label: "Spend", num: true, format: lakhToCrore },
                        { key: "leads", label: "Leads", num: true, format: num },
                        { key: "applications", label: "Applications", num: true, format: num },
                        { key: "extra_policies", label: "Extra policies", num: true, format: num },
                      ]} />
                    </Card>
                  </>
                );
              }}
            </Load>
            <SeasonReport query={query} products={meta.products} product={id} />
            <Load path={scoped("product-regions")}>
              {({ regions }) => (
                <Card title="Regional performance" note="Contribution and ROMI are model estimates with one assumed margin.">
                  <Bars data={regions} label="region" value="policies" name="Policies sold" />
                  <Table rows={regions} columns={[
                    { key: "region", label: "Region" },
                    { key: "policies", label: "Policies", num: true, format: num },
                    { key: "spend_lakh", label: "Media spend", num: true, format: lakhToCrore },
                    { key: "incremental_policies", label: "Incremental", num: true, format: num },
                    { key: "contribution", label: "Contribution", num: true, format: crore },
                    { key: "romi", label: "ROMI", num: true, format: signed },
                  ]} />
                </Card>
              )}
            </Load>
            <Load path="churn">
              {(r) => {
                const mine = r.by_product.find((p) => p.group === id);
                return (
                  <Card title="Renewals" note="Synthetic renewal data for all regions. The reasons are for all products together; they are associations, not proof of cause.">
                    {mine ? <p><b>{pct(mine.left_share, 1)}</b> of {name} customers due did not renew, against {pct(r.left_share, 1)} for all products.</p>
                      : <p>There are no renewals to study for this product.</p>}
                    <p>Factors most associated with leaving, across all products:</p>
                    <ul>{r.drivers.slice(0, 3).map((x) => <li key={x.driver}>{x.driver}: +{dec(x.effect * 100, 1)} points</li>)}</ul>
                  </Card>
                );
              }}
            </Load>
          </>
        );
      }}
    </Load>
  );
}

export default function Policy({ meta, query }) {
  const [params] = useSearchParams();
  const id = params.get("id");
  const known = meta.products.some((p) => p.id === id);
  return (
    <Page title="Product history" intro="What the data holds about one insurance product, in one place. These are not individual customer policies.">
      {known ? <History key={id} id={id} meta={meta} query={query} /> : (
        <>
          <p>Choose a product, or use the search box at the top.</p>
          <ul className="choices">
            {meta.products.map((p) => <li key={p.id}><Link to={`/policy?id=${p.id}${query ? `&${query}` : ""}`}>{p.name}</Link></li>)}
          </ul>
        </>
      )}
    </Page>
  );
}
