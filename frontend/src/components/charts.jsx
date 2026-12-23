import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { compact, num } from "../format.js";

const axis = { tick: { fill: "var(--muted)", fontSize: 12 }, tickLine: false, stroke: "var(--grid)" };
const tip = {
  contentStyle: { background: "var(--surface)", border: "1px solid var(--grid)", borderRadius: 8 },
  labelStyle: { color: "var(--text)" }, itemStyle: { color: "var(--text)" },
};
const legend = <Legend formatter={(v) => <span style={{ color: "var(--muted)" }}>{v}</span>} />;

/** series: [{key, name, color, dashed}] */
export function Lines({ data, x, series, height = 280, format = num }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ left: 4, right: 12, top: 8 }}>
        <CartesianGrid stroke="var(--grid)" vertical={false} />
        <XAxis dataKey={x} {...axis} minTickGap={28} />
        <YAxis {...axis} tickFormatter={compact} width={52} />
        <Tooltip {...tip} formatter={(v) => format(v)} />
        {series.length > 1 && legend}
        {series.map((s) => (
          <Line key={s.key} dataKey={s.key} name={s.name} stroke={s.color} strokeWidth={2}
            strokeDasharray={s.dashed ? "5 4" : undefined} dot={false} isAnimationActive={false} />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}

export function Stack({ data, x, series, height = 300 }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ left: 4, right: 12, top: 8 }}>
        <CartesianGrid stroke="var(--grid)" vertical={false} />
        <XAxis dataKey={x} {...axis} minTickGap={28} />
        <YAxis {...axis} tickFormatter={compact} width={52} />
        <Tooltip {...tip} formatter={(v) => num(v)} />
        {legend}
        {series.map((s) => (
          <Area key={s.key} dataKey={s.key} name={s.name} stackId="1" fill={s.color}
            stroke="var(--surface)" strokeWidth={1} fillOpacity={0.9} isAnimationActive={false} />
        ))}
      </AreaChart>
    </ResponsiveContainer>
  );
}

/** Horizontal bars, one measure. `color` is a CSS colour or a function of the row. */
export function Bars({ data, label, value, color = "var(--s1)", format = num, name }) {
  return (
    <ResponsiveContainer width="100%" height={Math.max(160, data.length * 32 + 40)}>
      <BarChart data={data} layout="vertical" margin={{ left: 8, right: 16 }}>
        <CartesianGrid stroke="var(--grid)" horizontal={false} />
        <XAxis type="number" {...axis} tickFormatter={format === num ? compact : format} />
        <YAxis type="category" dataKey={label} width={170} {...axis} />
        <Tooltip {...tip} cursor={{ fill: "var(--grid)", opacity: 0.4 }} formatter={(v) => format(v)} />
        <Bar dataKey={value} name={name ?? value} radius={[0, 4, 4, 0]} barSize={18} isAnimationActive={false}>
          {data.map((row, i) => <Cell key={i} fill={typeof color === "function" ? color(row) : color} />)}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

/** Two measures of the same unit side by side. */
export function Pairs({ data, x, series, format = num }) {
  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={data} margin={{ left: 4, right: 12 }} barGap={2}>
        <CartesianGrid stroke="var(--grid)" vertical={false} />
        <XAxis dataKey={x} {...axis} interval={0} angle={-20} textAnchor="end" height={64} />
        <YAxis {...axis} tickFormatter={compact} width={52} />
        <Tooltip {...tip} cursor={{ fill: "var(--grid)", opacity: 0.4 }} formatter={(v) => format(v)} />
        {legend}
        {series.map((s) => <Bar key={s.key} dataKey={s.key} name={s.name} fill={s.color} radius={[4, 4, 0, 0]} isAnimationActive={false} />)}
      </BarChart>
    </ResponsiveContainer>
  );
}
