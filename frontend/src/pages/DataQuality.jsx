import { Card, Load, Page, Table, Tiles } from "../components/ui.jsx";

const MARK = { Passed: "✓", Warning: "⚠", Failed: "✕" };

export default function DataQuality() {
  return (
    <Page title="Data quality" intro="Checks on the data the model learns from, and what each problem would do to the results.">
      <Load path="data-quality">
        {(d) => (
          <>
            <Tiles items={Object.entries(d.summary).map(([k, v]) => [k, String(v), "checks"])} />
            <Card title="Checks" note="Run on the cleaned data each time this page loads.">
              <Table rows={d.checks} columns={[
                { key: "check", label: "Check" },
                { key: "status", label: "Status", format: (v) => `${MARK[v]} ${v}` },
                { key: "detail", label: "What was found", wide: true },
                { key: "impact", label: "Why it matters", wide: true },
              ]} />
            </Card>
          </>
        )}
      </Load>
    </Page>
  );
}
