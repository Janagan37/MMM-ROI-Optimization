import { Card, Load, Page } from "../components/ui.jsx";
import { crore } from "../format.js";

export default function Recommendations() {
  return (
    <Page title="Business recommendations" intro="Generated from the current model run at today's total budget with a ±30% channel limit.">
      <Load path="recommendations">
        {(d) => (
          <>
            <p className="note">{d.caveat} Estimated yearly net contribution gain: <b>{crore(d.yearly_net_gain)}</b>.</p>
            {d.items.map((item) => (
              <Card key={item.title} title={item.title}>
                <p>{item.why}</p>
                <p className="note">Confidence: <b>{item.confidence}</b>. Next step: {item.next_step}</p>
              </Card>
            ))}
          </>
        )}
      </Load>
    </Page>
  );
}
