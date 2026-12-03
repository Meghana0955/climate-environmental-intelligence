"use client";

import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

interface Props {
  title: string;
  unit: string;
  times: string[];
  values: number[];
  color?: string;
  reference?: { value: number; label: string };
}

const hour = (iso: string) => iso.slice(11, 16);

export function TrendChart({ title, unit, times, values, color = "var(--primary)", reference }: Props) {
  const data = times.map((t, i) => ({ t, v: values[i] }));
  return (
    <figure>
      <figcaption className="mb-2 flex items-baseline justify-between">
        <span className="font-display text-lg">{title}</span>
        <span className="text-sm text-muted">{unit}, next 24 h</span>
      </figcaption>
      <div className="h-48">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 6, right: 8, bottom: 0, left: -18 }}>
            <CartesianGrid stroke="var(--line)" vertical={false} />
            <XAxis dataKey="t" tickFormatter={hour} interval={5} tick={{ fill: "var(--muted)", fontSize: 12 }} tickLine={false} axisLine={{ stroke: "var(--line)" }} />
            <YAxis tick={{ fill: "var(--muted)", fontSize: 12 }} tickLine={false} axisLine={false} domain={["auto", "auto"]} />
            <Tooltip
              formatter={(v) => [`${v} ${unit}`, title]}
              labelFormatter={(l) => hour(String(l))}
              contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", borderRadius: 6, color: "var(--ink)" }}
            />
            {reference && (
              <ReferenceLine y={reference.value} stroke="var(--accent)" strokeDasharray="4 4"
                label={{ value: reference.label, fill: "var(--accent-text)", fontSize: 12, position: "insideTopRight" }} />
            )}
            <Line type="monotone" dataKey="v" stroke={color} strokeWidth={2} dot={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}
