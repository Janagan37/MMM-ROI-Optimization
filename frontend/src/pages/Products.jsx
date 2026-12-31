import { Card, Load, Page, Table } from "../components/ui.jsx";
import { Bars } from "../components/charts.jsx";
import { crore, lakhToCrore, num, pct, rupees, signed } from "../format.js";
import { Link } from "react-router-dom";

export default function Products({ query, meta }) {
  const nameOf = (list, id) => list.find((x) => x.id === id)?.name ?? id;
  return (
    <Page title="Insurance products" intro="Demand trend, economics and marketing support for each product.">
      <Load path={`products?${query}`}>
        {(d) => (
          <>
            <Card title="Product performance" note="Growth compares the last 52 weeks with the 52 before. Contribution is first-year only and uses one assumed margin for every product, so profit rankings are provisional. All figures are synthetic. Select a product name for its history.">
              <Table search rows={d.products} columns={[
                { key: "name", label: "Product", format: (v, r) => <Link to={`/policy?id=${r.product_id}`}>{v}</Link> }, { key: "segment", label: "Segment", text: true }, { key: "status", label: "Status" },
                { key: "policies", label: "Policies", num: true, format: num },
                { key: "growth", label: "Demand growth", num: true, format: signed },
                { key: "spend_lakh", label: "Media spend", num: true, format: lakhToCrore },
                { key: "incremental_policies", label: "Incremental", num: true, format: num },
                { key: "contribution_per_policy", label: "Contribution / policy", num: true, format: rupees },
                { key: "romi", label: "ROMI", num: true, format: signed },
              ]} />
            </Card>
            <Card title="Product profitability (provisional)" note="Premium and commission are recorded; claims and servicing are covered by one assumed margin. Renewal value is not included.">
              <Table rows={d.products} columns={[
                { key: "name", label: "Product" },
                { key: "premium", label: "Premium sold", num: true, format: crore },
                { key: "commission_rate", label: "Commission rate", num: true, format: (v) => pct(v, 1) },
                { key: "incremental_contribution", label: "Incremental contribution", num: true, format: crore },
                { key: "spend_lakh", label: "Media spend", num: true, format: lakhToCrore },
                { key: "net_contribution", label: "Net of media", num: true, format: crore },
              ]} />
            </Card>
            <Card title="Product opportunity score" note={`Weights: ${Object.entries(d.weights).map(([k, w]) => `${k.replaceAll("_", " ")} ${w * 100}%`).join(", ")}.`}>
              <Bars data={d.scores} label="name" value="score" name="Score (0-100)" />
              <Table fold rows={d.scores.map((s) => ({ ...s, ...s.components }))} columns={[
                { key: "name", label: "Product" }, { key: "score", label: "Score", num: true },
                ...Object.keys(d.weights).map((k) => ({ key: k, label: k.replaceAll("_", " "), num: true, format: num })),
                { key: "reason", label: "Why", wide: true },
              ]} />
              <ul className="note">{Object.keys(d.weights).map((k) => <li key={k}><b>{k.replaceAll("_", " ")}</b>: {d.anchors[k]}</li>)}</ul>
            </Card>
            <Card title="Which channels promote each product (spend)">
              <Table rows={d.channel_mix} columns={[
                { key: "product_id", label: "Product", format: (v) => nameOf(meta.products, v) },
                { key: "channel_id", label: "Channel", format: (v) => nameOf(meta.channels, v) },
                { key: "spend_lakh", label: "Spend", num: true, format: lakhToCrore },
              ]} />
            </Card>
            <Card title="Policies by product and region">
              <Table rows={d.region_sales} columns={[
                { key: "product_id", label: "Product", format: (v) => nameOf(meta.products, v) },
                { key: "region_id", label: "Region", format: (v) => nameOf(meta.regions, v) },
                { key: "policies_issued", label: "Policies", num: true, format: num },
              ]} />
            </Card>
            <Card title="Product catalogue, including discontinued" note="Names and status notes come from public search results and are not verified against starhealth.in.">
              <Table rows={d.catalogue} columns={[{ key: "name", label: "Product" }, { key: "segment", label: "Segment" }, { key: "status", label: "Status" }, { key: "note", label: "Public note" }]} />
            </Card>
          </>
        )}
      </Load>
    </Page>
  );
}
