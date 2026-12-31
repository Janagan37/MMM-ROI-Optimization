import { Card, Load, Page, Table } from "../components/ui.jsx";
import { day } from "../format.js";

export default function Activity() {
  return (
    <Page title="Activity history" intro="Every decision, review and test recorded in the app, newest first. Entries are added, never changed.">
      <Load path="audit">
        {({ events }) => (
          <Card title="Audit trail" note="Without access keys, names are whatever was typed and are marked as not verified.">
            <Table search rows={events} columns={[
              { key: "at", label: "When", format: (v) => `${day(v)}, ${v.slice(11, 16)}` },
              { key: "actor", label: "Who" },
              { key: "verified", label: "Identity", format: (v) => (v ? "Verified by key" : "Not verified") },
              { key: "action", label: "What" }, { key: "subject", label: "About" },
              { key: "run_id", label: "Model run", format: (v) => v ?? "—" },
              { key: "comment", label: "Comment", wide: true },
            ]} />
          </Card>
        )}
      </Load>
    </Page>
  );
}
