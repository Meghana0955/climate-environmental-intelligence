import { AlertTriangle, Info, Leaf, Sparkles, Sun, Thermometer, Umbrella, Wind } from "lucide-react";
import Link from "next/link";
import { Reveal } from "@/components/motion";
import type { Level, Tip } from "@/lib/weather";

const ICON: Record<string, typeof Info> = { air: Leaf, uv: Sun, heat: Thermometer, cold: Thermometer, rain: Umbrella, wind: Wind };
const LEVEL: Record<Level, { label: string; chip: string; Icon: typeof Info }> = {
  info: { label: "Good to know", chip: "bg-primary/15 text-primary", Icon: Info },
  caution: { label: "Take care", chip: "bg-accent/20 text-accent-text", Icon: AlertTriangle },
  warning: { label: "Important", chip: "bg-danger/15 text-danger", Icon: AlertTriangle },
};

export function Guidance({ tips, place, pm25 }: { tips: Tip[]; place: string; pm25: number | null }) {
  const asks = [
    `Is it safe to exercise outdoors in ${place} today?`,
    ...(pm25 !== null ? [`What does a PM2.5 of ${pm25.toFixed(1)} µg/m³ mean for my health?`] : []),
    "Why does air quality get worse in some seasons?",
  ];
  return (
    <div className="grid gap-6 lg:grid-cols-[1.2fr_0.8fr]">
      <div>
        {tips.length === 0 ? (
          <p className="text-muted">Nothing unusual right now. Conditions look comfortable.</p>
        ) : (
          <ul className="space-y-3">
            {tips.map((t, i) => {
              const L = LEVEL[t.level];
              const Icon = ICON[t.id] ?? Info;
              return (
                <Reveal as="li" key={t.id} delay={i * 80} className="flex gap-4 rounded-2xl border border-line bg-surface/60 p-4">
                  <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-primary/12 text-primary" aria-hidden="true"><Icon size={18} /></span>
                  <div>
                    <p className="flex flex-wrap items-center gap-2 font-semibold">
                      {t.title}
                      <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${L.chip}`}><L.Icon size={11} aria-hidden /> {L.label}</span>
                    </p>
                    <p className="mt-1 text-[0.95rem] text-muted">{t.body}</p>
                  </div>
                </Reveal>
              );
            })}
          </ul>
        )}
        <p className="mt-3 text-xs text-muted">General guidance based on current readings, not medical advice.</p>
      </div>

      <Reveal className="glass p-5 !rounded-2xl">
        <p className="flex items-center gap-2 font-semibold"><Sparkles size={16} className="text-primary" aria-hidden /> Ask the assistant</p>
        <p className="mt-1 text-sm text-muted">Answers use the library plus these live readings.</p>
        <ul className="mt-4 space-y-2">
          {asks.map((q) => (
            <li key={q}>
              <Link href={`/chat?q=${encodeURIComponent(q)}`}
                className="block rounded-xl border border-line bg-surface/70 px-3.5 py-2.5 text-[0.95rem] transition hover:-translate-y-0.5 hover:border-primary">
                {q}
              </Link>
            </li>
          ))}
        </ul>
      </Reveal>
    </div>
  );
}
