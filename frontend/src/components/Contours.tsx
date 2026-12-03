/** Isobar-style contour lines: the project's signature motif. Deterministic, decorative. */
function ring(i: number, cx: number, cy: number): string {
  const base = 22 + i * 17;
  const pts: string[] = [];
  for (let k = 0; k <= 120; k++) {
    const t = (k / 120) * Math.PI * 2;
    const wobble = 1 + 0.11 * Math.sin(3 * t + i * 0.9) + 0.06 * Math.sin(5 * t + i * 1.7) + 0.03 * Math.sin(9 * t + i);
    const x = cx + base * 1.25 * wobble * Math.cos(t);
    const y = cy + base * wobble * Math.sin(t);
    pts.push(`${k === 0 ? "M" : "L"}${x.toFixed(1)} ${y.toFixed(1)}`);
  }
  return pts.join(" ") + "Z";
}

export function Contours({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 520 440" className={className} aria-hidden="true" fill="none">
      {Array.from({ length: 11 }, (_, i) => (
        <path
          key={i}
          d={ring(i, 260, 220)}
          stroke={i === 4 ? "var(--accent)" : "var(--primary)"}
          strokeOpacity={i === 4 ? 0.9 : 0.16 + (10 - i) * 0.025}
          strokeWidth={i === 4 ? 1.6 : 1}
        />
      ))}
      <circle cx="260" cy="220" r="3.5" fill="var(--accent)" />
    </svg>
  );
}
