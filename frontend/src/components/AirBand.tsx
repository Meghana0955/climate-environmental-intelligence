const BANDS = [
  { label: "Good", color: "#00e400" },
  { label: "Moderate", color: "#ffff00" },
  { label: "Unhealthy for Sensitive Groups", color: "#ff7e00" },
  { label: "Unhealthy", color: "#ff0000" },
  { label: "Very Unhealthy", color: "#8f3f97" },
  { label: "Hazardous", color: "#7e0023" },
];

/** Six-step scale with the current band marked. The label is always shown as text. */
export function AirBand({ status }: { status: string }) {
  const idx = BANDS.findIndex((b) => b.label === status);
  return (
    <div>
      <div className="flex gap-1" role="img" aria-label={`Air quality band: ${status}`}>
        {BANDS.map((b, i) => (
          <span key={b.label} className="h-2 flex-1 rounded-sm"
            style={{ background: b.color, opacity: i === idx ? 1 : 0.28, outline: i === idx ? "2px solid var(--ink)" : "none", outlineOffset: 1 }} />
        ))}
      </div>
      <p className="mt-2 text-sm font-medium">{idx === -1 ? "No data" : status}</p>
    </div>
  );
}
