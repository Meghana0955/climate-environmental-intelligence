import { Reveal } from "@/components/motion";
import type { CurrentAirQuality } from "@/lib/types";
import { AirBand } from "../AirBand";

const fmt = (v: unknown, d = 1) => (typeof v === "number" ? v.toFixed(d) : "—");

const OTHERS: Array<[string, string, number]> = [
  ["Ozone (O₃)", "ozone", 0], ["Nitrogen dioxide (NO₂)", "nitrogen_dioxide", 1],
  ["Sulphur dioxide (SO₂)", "sulphur_dioxide", 1], ["Carbon monoxide (CO)", "carbon_monoxide", 0],
];

export function AirPanel({ air }: { air: CurrentAirQuality | null }) {
  if (!air) {
    return <p className="text-muted">Air-quality readings are unavailable for this location right now.</p>;
  }
  return (
    <div>
      <div className="grid gap-4 sm:grid-cols-2">
        {[["PM2.5", "fine particles", air.pm2_5, air.pm2_5_status], ["PM10", "coarse particles", air.pm10, air.pm10_status]].map(([name, kind, value, status], i) => (
          <Reveal key={String(name)} delay={i * 90} className="glass p-5 !rounded-2xl">
            <p className="text-sm text-muted">{name} <span className="opacity-80">({kind})</span></p>
            <p className="num mt-1 font-display text-4xl">{fmt(value)} <span className="text-base text-muted">µg/m³</span></p>
            <div className="mt-4"><AirBand status={String(status)} /></div>
          </Reveal>
        ))}
      </div>
      <ul className="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
        {OTHERS.map(([label, key, digits], i) => (
          <Reveal as="li" key={key} delay={i * 60} className="rounded-xl border border-line bg-surface/60 p-3.5">
            <p className="text-xs text-muted">{label}</p>
            <p className="num font-display text-xl">{fmt(air[key], digits)} <span className="text-xs text-muted">µg/m³</span></p>
          </Reveal>
        ))}
      </ul>
    </div>
  );
}
