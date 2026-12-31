import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, LabelList, Legend, Line,
  ComposedChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { compact, monthLabel, num } from "../format.js";

const axis = { tick: { fill: "var(--muted)", fontSize: 14 }, tickLine: false, stroke: "var(--grid)" };
const tip = {
  contentStyle: { background: "var(--surface)", border: "1px solid var(--grid)", borderRadius: 8 },
  labelStyle: { color: "var(--text)" }, itemStyle: { color: "var(--text)" },
};
const legend = <Legend itemSorter={null} verticalAlign="top" height={36} iconType="circle" formatter={(v) => <span style={{ color: "var(--muted)" }}>{v}</span>} />;

/** Room for category names: narrower on a phone so the bars keep some space. */
const narrow = () => window.innerWidth < 600;
const labelWidth = () => (narrow() ? 130 : 220);
const capital = (v) => String(v).charAt(0).toUpperCase() + String(v).slice(1);

/** Round axis steps that include zero and leave room left of a negative bar for its value label. */
function axisTicks(values) {
  const lo = Math.min(0, ...values), hi = Math.max(0, ...values);
  const span = hi - lo || 1;
  const rough = span / (narrow() ? 3 : 5);
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = power * [1, 2, 2.5, 5, 10].find((m) => m * power >= rough);
  const first = lo < 0 ? Math.floor((lo - span * (narrow() ? 0.6 : 0.1)) / step) : 0;
  const last = Math.ceil((hi + span * 0.05) / step);
  return Array.from({ length: last - first + 1 }, (_, i) => +((first + i) * step).toPrecision(12));
}

/** series: [{key, name, color, dashed}] */
export function Lines({ data, x, series, height = 280, format = num }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart data={data} margin={{ left: 4, right: 12, top: 8 }}>
        <CartesianGrid stroke="var(--grid)" vertical={false} />
        <XAxis dataKey={x} {...axis} minTickGap={28} tickFormatter={monthLabel} />
        <YAxis {...axis} tickFormatter={compact} width={52} />
        <Tooltip {...tip} formatter={(v) => format(v)} labelFormatter={monthLabel} />
        {series.length > 1 && legend}
        {series.length === 1
          ? <Area dataKey={series[0].key} name={series[0].name} stroke={series[0].color} strokeWidth={2}
              fill={series[0].color} fillOpacity={0.12} dot={false} isAnimationActive={false} />
          : series.map((s) => (
            <Line key={s.key} dataKey={s.key} name={s.name} stroke={s.color} strokeWidth={2}
              strokeDasharray={s.dashed ? "5 4" : undefined} dot={false} isAnimationActive={false} />
          ))}
      </ComposedChart>
    </ResponsiveContainer>
  );
}

export function Stack({ data, x, series, height = 320 }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ left: 4, right: 12, top: 8 }} barCategoryGap="18%">
        <CartesianGrid stroke="var(--grid)" vertical={false} />
        <XAxis dataKey={x} {...axis} minTickGap={16} tickFormatter={monthLabel} />
        <YAxis {...axis} tickFormatter={compact} width={52} />
        <Tooltip {...tip} cursor={{ fill: "var(--grid)", opacity: 0.4 }} formatter={(v) => num(v)} labelFormatter={monthLabel} />
        {legend}
        {series.map((s) => (
          <Bar key={s.key} dataKey={s.key} name={s.name} stackId="1" fill={s.color}
            stroke="var(--surface)" strokeWidth={1} isAnimationActive={false} />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}

/** One small filled chart per item. `shared` puts them all on one scale so they can be compared;
 *  `mark` draws a labelled vertical line, such as today's level. */
export function Multiples({ items, data, x, height = 160, format = num, shared, mark }) {
  const all = data.flatMap((row) => items.map((i) => row[i.key] ?? 0));
  const step = 5000;
  const domain = shared ? [Math.floor(Math.min(0, ...all) / step) * step, Math.ceil(Math.max(0, ...all) / step) * step] : undefined;
  const ticks = shared ? Array.from({ length: (domain[1] - domain[0]) / step + 1 }, (_, i) => domain[0] + i * step) : undefined;
  return (
    <div className="multiples">
      {items.map((item) => (
        <figure key={item.key}>
          <figcaption>{item.name}</figcaption>
          <ResponsiveContainer width="100%" height={height}>
            <AreaChart data={data} margin={{ left: 0, right: 10, top: 16 }}>
              <CartesianGrid stroke="var(--grid)" vertical={false} />
              <XAxis dataKey={x} {...axis} minTickGap={24} tickFormatter={monthLabel} />
              <YAxis {...axis} tickFormatter={compact} width={48} domain={domain} ticks={ticks} />
              <Tooltip {...tip} formatter={(v) => format(v)} labelFormatter={monthLabel} />
              {shared && <ReferenceLine y={0} stroke="var(--muted)" />}
              {mark && <ReferenceLine x={mark.x} stroke="var(--muted)" strokeDasharray="4 4"
                label={{ value: mark.label, position: "top", fill: "var(--muted)", fontSize: 13 }} />}
              <Area dataKey={item.key} name={item.name} stroke="var(--s1)" strokeWidth={2} fill="var(--s1)"
                fillOpacity={0.16} dot={false} isAnimationActive={false} />
            </AreaChart>
          </ResponsiveContainer>
        </figure>
      ))}
    </div>
  );
}

/** Horizontal bars, one measure, largest first, each with its value. */
export function Bars({ data, label, value, color = "var(--s1)", format = num, name }) {
  const rows = [...data].sort((a, b) => b[value] - a[value]);
  const ticks = axisTicks(rows.map((r) => r[value]));
  return (
    <ResponsiveContainer width="100%" height={Math.max(180, rows.length * (narrow() ? 76 : 44) + 40)}>
      <BarChart data={rows} layout="vertical" margin={{ left: 8, right: 64 }}>
        <CartesianGrid stroke="var(--grid)" horizontal={false} />
        <XAxis type="number" {...axis} tickFormatter={format === num ? compact : format}
          domain={[ticks[0], ticks.at(-1)]} ticks={ticks} />
        <YAxis type="category" dataKey={label} width={labelWidth()} {...axis} tickFormatter={capital} />
        <Tooltip {...tip} cursor={{ fill: "var(--grid)", opacity: 0.4 }} formatter={(v) => format(v)} />
        {rows.some((r) => r[value] < 0) && <ReferenceLine x={0} stroke="var(--muted)" />}
        <Bar dataKey={value} name={name ?? value} radius={[0, 4, 4, 0]} barSize={18} isAnimationActive={false}>
          {rows.map((row, i) => <Cell key={i} fill={typeof color === "function" ? color(row) : color} />)}
          <LabelList dataKey={value} position="right" formatter={format} fill="var(--text)" fontSize={14} />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

/** Two measures of the same unit side by side. */
export function Pairs({ data, x, series, format = num }) {
  const rows = [...data].sort((a, b) => b[series[0].key] - a[series[0].key]);
  return (
    <ResponsiveContainer width="100%" height={rows.length * 52 + 60}>
      <BarChart data={rows} layout="vertical" margin={{ left: 8, right: 48 }} barGap={2}>
        <CartesianGrid stroke="var(--grid)" horizontal={false} />
        <XAxis type="number" {...axis} tickFormatter={format === num ? compact : format} />
        <YAxis type="category" dataKey={x} width={labelWidth()} {...axis} />
        <Tooltip {...tip} cursor={{ fill: "var(--grid)", opacity: 0.4 }} formatter={(v) => format(v)} />
        {legend}
        {series.map((s) => (
          <Bar key={s.key} dataKey={s.key} name={s.name} fill={s.color} radius={[0, 4, 4, 0]} barSize={14} isAnimationActive={false}>
            <LabelList dataKey={s.key} position="right" formatter={format} fill="var(--text)" fontSize={13} />
          </Bar>
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}
