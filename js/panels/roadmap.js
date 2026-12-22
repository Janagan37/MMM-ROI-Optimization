import { $ } from "../format.js";

const PHASES = [
  ["1", "Business understanding and data discovery", ["Understand existing marketing activities", "Identify channels and sources", "Prepare the data requirement document", "Assess data availability and quality"], "Data Source Mapping and Requirement Document"],
  ["2", "Data collection and integration", ["Collect internal data where authorized", "Collect public external data", "Build collection pipelines", "Clean, standardize and integrate"], "Integrated Marketing Analytics Dataset"],
  ["3", "Exploratory data analysis", ["Analyse sales and spend history", "Find trends and seasonal patterns", "Analyse external factors"], "Exploratory Data Analysis Report"],
  ["4", "Model development", ["Baseline regression models", "Marketing Mix Modeling", "Adstock and saturation", "Validate model performance"], "Marketing Mix Modeling Solution"],
  ["5", "ROI and incrementality analysis", ["Channel-wise incremental policies", "CAC, cost per policy, contribution profit, ROMI", "Validate through experiments where possible"], "Marketing Contribution and ROI Report"],
  ["6", "Budget optimization", ["Response curves and diminishing returns", "Simulate allocation scenarios", "Recommend optimized spending"], "Marketing Budget Optimization Report"],
  ["7", "Dashboard and deployment", ["Build the interactive dashboard", "Implement monitoring", "Establish periodic data updates", "Deploy in the approved environment"], "Marketing Analytics and ROI Dashboard"],
];

export function renderRoadmap() {
  $("phases").innerHTML = PHASES.map(
    (p) =>
      `<div class="phase"><span class="n">PHASE ${p[0]}</span><h3>${p[1]}</h3><ul>${p[2].map((x) => `<li>${x}</li>`).join("")}</ul><div class="dl">Deliverable: ${p[3]}</div></div>`
  ).join("");
}
