import { Card, Load, Page, Table } from "../components/ui.jsx";

export default function Competitors() {
  return (
    <Page title="Competitor intelligence" intro="Public information only, with its source. Anything not publicly available is marked, never estimated.">
      <Load path="competitors">
        {({ facts }) => [...new Set(facts.map((f) => f.insurer))].map((insurer) => (
          <Card key={insurer} title={insurer}>
            <Table rows={facts.filter((f) => f.insurer === insurer)} columns={[
              { key: "product", label: "Product" }, { key: "topic", label: "Topic" }, { key: "detail", label: "Detail", wide: true },
              { key: "verification", label: "Status" }, { key: "accessed", label: "Accessed" },
              { key: "source_url", label: "Source", format: (v) => (v?.startsWith("https://") ? <a href={v} target="_blank" rel="noreferrer">Open</a> : "none") },
            ]} />
          </Card>
        ))}
      </Load>
    </Page>
  );
}
