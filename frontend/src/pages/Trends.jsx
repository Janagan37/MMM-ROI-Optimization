import { useState } from "react";
import { Card, Load, Page, Table, Tiles } from "../components/ui.jsx";
import { Bars, Lines } from "../components/charts.jsx";
import { dec, num, pct, pivot, signed } from "../format.js";

function Keywords({ data, growth }) {
  const [word, setWord] = useState(growth[0]?.keyword);
  const [other, setOther] = useState("");
  return (
    <Card title="Search interest (0-100)" note="Synthetic stand-in for a Google Trends export. National: the region filter does not apply, and year on year always compares the latest two years.">
      <label className="inline">Keyword
        <select value={word} onChange={(e) => setWord(e.target.value)}>
          {growth.map((g) => <option key={g.keyword}>{g.keyword}</option>)}
        </select>
      </label>
      <label className="inline">Compare with
        <select value={other} onChange={(e) => setOther(e.target.value)}>
          <option value="">Nothing</option>
          {growth.filter((g) => g.keyword !== word).map((g) => <option key={g.keyword}>{g.keyword}</option>)}
        </select>
      </label>
      <Lines data={pivot(data, "month", "keyword", "interest")} x="month" format={(v) => dec(v, 1)} series={[
        { key: word, name: word, color: "var(--s1)" },
        ...(other && other !== word ? [{ key: other, name: other, color: "var(--s2)" }] : []),
      ]} />
      <Table rows={growth} columns={[{ key: "keyword", label: "Keyword" }, { key: "growth", label: "Year on year", num: true, format: signed }]} />
    </Card>
  );
}

export default function Trends({ query, meta }) {
  return (
    <Page title="Social and search trends" intro="What people search for and complain about. Sample posts are synthetic; sentiment uses a simple word list.">
      <Load path={`trends?${query}`}>
        {(d) => (
          <>
            <div className="grid">
            <Keywords data={d.keywords} growth={d.keyword_growth} />
            <Card title="Customer concerns" note="Net sentiment runs from -1 (all negative) to +1 (all positive). High-volume negative themes point to product or service opportunities.">
              <Bars data={d.themes} label="themes" value="posts" name="Posts" />
              <Table fold rows={d.themes} columns={[
                { key: "themes", label: "Theme" }, { key: "posts", label: "Posts", num: true, format: num },
                { key: "net_sentiment", label: "Net sentiment", num: true, format: dec },
                { key: "negative_share", label: "Negative share", num: true, format: pct },
              ]} />
            </Card>
            </div>
            <Card title="Sentiment over time (synthetic)" note={`Sample: ${num(d.sentiment.sample)} synthetic posts from ${d.sentiment.sources.join(", ")}. This is not real customer opinion.`}>
              <Tiles items={[
                ["Positive", num(d.sentiment.positive)], ["Neutral", num(d.sentiment.neutral)], ["Negative", num(d.sentiment.negative)],
              ]} />
              <Lines data={d.sentiment.monthly} x="month" series={[
                { key: "positive", name: "Positive", color: "var(--s3)" }, { key: "neutral", name: "Neutral", color: "var(--s1)" },
                { key: "negative", name: "Negative", color: "var(--s8)" },
              ]} />
            </Card>
            <div className="grid">
              <Card title="Sentiment by insurer (synthetic)">
                <Table rows={d.insurers} columns={[{ key: "insurer", label: "Insurer" }, { key: "posts", label: "Posts", num: true }, { key: "net_sentiment", label: "Net sentiment", num: true, format: dec }]} />
              </Card>
              <Card title="Regional search interest">
                <Table rows={Object.entries(d.regional_interest).map(([id, v]) => ({ id, v }))} columns={[
                  { key: "id", label: "Region", format: (v) => meta.regions.find((r) => r.id === v)?.name ?? v },
                  { key: "v", label: "Average interest", num: true, format: (v) => dec(v, 1) },
                ]} />
              </Card>
            </div>
            <Card title="Recent sample posts">
              <Table rows={d.sample_posts} columns={[
                { key: "posted", label: "Date" }, { key: "source", label: "Source" }, { key: "insurer", label: "Insurer" }, { key: "body", label: "Post", wide: true },
                { key: "sentiment", label: "Tone", format: (v) => (v > 0 ? "Positive" : v < 0 ? "Negative" : "Neutral") },
              ]} />
            </Card>
          </>
        )}
      </Load>
    </Page>
  );
}
