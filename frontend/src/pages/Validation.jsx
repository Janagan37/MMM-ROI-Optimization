import { Card, Load, Page, Table, Tiles } from "../components/ui.jsx";
import { Lines, Multiples } from "../components/charts.jsx";
import { day, num, pct, pivot, signed } from "../format.js";

export default function Validation() {
  return (
    <Page title="Model validation" intro="How well the model predicts weeks it did not see, how stable its estimates are, and whether it recovers the known synthetic effects.">
      <Load path="model">
        {({ report: r, channels, run_id, trained_at }) => (
          <>
            <Tiles items={[
              ["Holdout error (MAPE)", pct(r.test_mape, 1), `last ${r.holdout_weeks} weeks`],
              ["Holdout R²", r.test_r2.toFixed(2)],
              ["Gradient boosting benchmark", pct(r.test_mape_gradient_boosting, 1), "prediction only"],
              ["Same week last year", pct(r.test_mape_same_week_last_year, 1), "naive benchmark"],
            ]} />
            <p className="note">Run {run_id}, trained {trained_at.slice(0, 16).replace("T", " ")}. Synthetic data follows the model's own curve shapes, so real data will fit worse than this.</p>
            <Card title="Actual and predicted weekly policies" note={`The last ${r.holdout_weeks} weeks were not used to fit this prediction.`}>
              <Lines data={r.actual_vs_predicted} x="week" series={[{ key: "actual", name: "Actual", color: "var(--s1)" }, { key: "predicted", name: "Predicted", color: "var(--s2)", dashed: true }]} />
            </Card>
            <Card title="Recovery of known channel effects" note="Only possible with synthetic data, where the true contribution is known.">
              <Table rows={r.recovery} columns={[
                { key: "channel_id", label: "Channel", format: (v) => channels[v] },
                { key: "true", label: "True policies", num: true, format: num },
                { key: "estimated", label: "Estimated", num: true, format: num },
                { key: "error", label: "Error", num: true, format: signed },
                { key: "ci_low", label: "90% interval", num: true, format: (v, row) => `${num(v)} to ${num(row.ci_high)}` },
              ]} />
            </Card>
            <Load path="model-performance">
              {(p) => (
                <Card title="Periods, regions and versions" note="Out of sample: the test weeks were not used in the fit. No separate validation period is held out. Accuracy by product is not available because the model does not estimate products separately. Real data will fit worse.">
                  <p>Training {day(p.periods.train.from)} to {day(p.periods.train.to)} ({p.periods.train.weeks} weeks). Test {day(p.periods.test.from)} to {day(p.periods.test.to)} ({p.periods.test.weeks} weeks). Last validated {day(p.validated_at)}.</p>
                  <p>Error in training weeks (in sample) {pct(p.train_mape, 2)}; in test weeks (out of sample) {pct(p.test_mape, 2)}. The 90% interval holds the true effect for {p.interval_coverage.inside} of {p.interval_coverage.total} channels.</p>
                  <Table rows={p.by_region} columns={[{ key: "region", label: "Region" }, { key: "test_mape", label: "Test error", num: true, format: (x) => pct(x, 1) }]} />
                  <Table rows={p.versions} columns={[
                    { key: "run_id", label: "Model version" }, { key: "created_at", label: "Trained", format: day },
                    { key: "test_mape", label: "Test error", num: true, format: (x) => pct(x, 2) },
                    { key: "test_r2", label: "Test R²", num: true, format: (x) => x?.toFixed(2) },
                  ]} />
                </Card>
              )}
            </Load>
            <Card title="Stability: weekly effect as more data arrives">
              <Multiples data={pivot(r.stability, "weeks_used", "channel_id", "weekly_incremental")} x="weeks_used"
                items={Object.entries(channels).map(([key, name]) => ({ key, name }))} />
            </Card>
          </>
        )}
      </Load>
    </Page>
  );
}
