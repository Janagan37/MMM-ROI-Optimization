import { Card, Load, Page, Table } from "../components/ui.jsx";
import { Bars, Stack } from "../components/charts.jsx";
import { lakhToCrore, num, rupees, signed, crore, groupData, groupSeries, wholeMonths } from "../format.js";

export default function Roi({ query, meta }) {
  return (
    <Page title="ROI and incremental contribution" intro="ROMI = (incremental contribution profit − media spend) ÷ media spend. Contribution per policy is premium × (margin − commission); margin is an assumption.">
      <Load path={`roi?${query}`}>
        {(d) => (
          <>
            <Card title="Return by channel" note={`Contribution margin ${(d.margin * 100).toFixed(0)}% before commission. The range is a 90% bootstrap interval. "Next ₹" is the return on a little extra spend at today's level.`}>
              <Bars data={d.channels} label="name" value="romi" name="ROMI" format={signed}
                color={(r) => (r.romi < 0 ? "var(--s8)" : "var(--s1)")} />
              <Table fold rows={d.channels} columns={[
                { key: "name", label: "Channel" },
                { key: "spend_lakh", label: "Spend", num: true, format: lakhToCrore },
                { key: "incremental_policies", label: "Incremental policies", num: true, format: num },
                { key: "contribution", label: "Contribution", num: true, format: crore },
                { key: "incremental_cac", label: "Incremental CAC", num: true, format: rupees },
                { key: "romi", label: "ROMI", num: true, format: signed },
                { key: "romi_low", label: "Range", num: true, format: (v, r) => `${signed(v)} to ${signed(r.romi_high)}` },
                { key: "marginal_romi", label: "Next ₹", num: true, format: signed },
              ]} />
            </Card>
            <Card title="Incremental policies by channel group over time" note="Incomplete first and last months are left out.">
              <Stack data={groupData(wholeMonths(d.monthly_incremental, meta), "month", "channel_id", "incremental_policies")} x="month" series={groupSeries} />
            </Card>
            <Card title="Top campaigns by spend" note="Campaign figures split each channel's modelled effect by adstocked spend. This is an allocation rule, not a separate measurement.">
              <Table rows={d.campaigns} columns={[
                { key: "campaign_id", label: "Campaign" },
                { key: "spend_lakh", label: "Spend", num: true, format: lakhToCrore },
                { key: "leads", label: "Leads", num: true, format: num },
                { key: "incremental_policies", label: "Incremental", num: true, format: num },
                { key: "romi", label: "ROMI", num: true, format: signed },
              ]} />
            </Card>
            <Card title="Return by region">
              <Table rows={d.regions} columns={[
                { key: "region_id", label: "Region", format: (v) => meta.regions.find((r) => r.id === v)?.name ?? v },
                { key: "spend_lakh", label: "Spend", num: true, format: lakhToCrore },
                { key: "incremental_policies", label: "Incremental", num: true, format: num },
                { key: "romi", label: "ROMI", num: true, format: signed },
              ]} />
            </Card>
            <Card title="Geo holdout experiments" note="Channel switched off in one region; measured by difference-in-differences and compared with the model. Not affected by filters.">
              <Table rows={d.experiments} columns={[
                { key: "id", label: "Experiment" }, { key: "start", label: "Start" }, { key: "weeks", label: "Weeks", num: true },
                { key: "measured_weekly_loss", label: "Measured loss / week", num: true, format: num },
                { key: "ci_low", label: "95% range", num: true, format: (v, r) => `${num(v)} to ${num(r.ci_high)}` },
                { key: "model_weekly_loss", label: "Model expected", num: true, format: num },
              ]} />
            </Card>
          </>
        )}
      </Load>
    </Page>
  );
}
