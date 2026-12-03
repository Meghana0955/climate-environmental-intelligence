import { CloudRain, Droplets, Gauge, Navigation, Sun, Thermometer } from "lucide-react";
import { Reveal } from "@/components/motion";
import type { CurrentWeather } from "@/lib/types";
import { compass, uvBand } from "@/lib/weather";

export function Metrics({ w }: { w: CurrentWeather }) {
  const night = w.is_day === 0;
  const uv = w.uv_index;
  const tiles = [
    { icon: Thermometer, label: "Feels like", value: `${Math.round(w.apparent_temperature)}`, unit: "°C", note: `Actual ${Math.round(w.temperature_2m)}°` },
    { icon: Droplets, label: "Humidity", value: `${w.relative_humidity_2m}`, unit: "%", note: w.relative_humidity_2m > 70 ? "Humid" : w.relative_humidity_2m < 30 ? "Dry" : "Comfortable" },
    {
      icon: Navigation, label: "Wind", value: `${Math.round(w.wind_speed_10m)}`, unit: "km/h", note: `From the ${compass(w.wind_direction_10m)}`,
      iconStyle: { transform: `rotate(${(w.wind_direction_10m + 180) % 360}deg)` },
    },
    { icon: Gauge, label: "Pressure", value: `${Math.round(w.surface_pressure)}`, unit: "hPa", note: "At the surface" },
    { icon: Sun, label: "UV index", value: uv === null || uv === undefined ? "—" : uv.toFixed(1), note: night ? "Night" : uv === null || uv === undefined ? "Unavailable" : uvBand(uv).label },
    { icon: CloudRain, label: "Rain now", value: (w.precipitation ?? 0).toFixed(1), unit: "mm", note: (w.precipitation ?? 0) > 0 ? "Raining" : "Dry" },
  ];
  return (
    <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-6">
      {tiles.map((t, i) => (
        <Reveal as="li" key={t.label} delay={i * 60} className="panel p-4 !rounded-2xl">
          <t.icon size={18} aria-hidden className="text-primary transition-transform duration-700" style={"iconStyle" in t ? t.iconStyle : undefined} />
          <p className="mt-3 text-sm text-muted">{t.label}</p>
          <p className="num whitespace-nowrap font-display text-2xl">{t.value}{"unit" in t && t.unit ? <span className="ml-1 font-sans text-xs text-muted">{t.unit}</span> : null}</p>
          <p className="text-xs text-muted">{t.note}</p>
        </Reveal>
      ))}
    </ul>
  );
}
