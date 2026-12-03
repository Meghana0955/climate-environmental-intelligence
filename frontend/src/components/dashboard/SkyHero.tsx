import { Bookmark, BookmarkCheck, Cloud, CloudFog, CloudLightning, CloudRain, CloudSnow, Locate, MessageSquare, Moon, Sun } from "lucide-react";
import Link from "next/link";
import type { CurrentWeather } from "@/lib/types";
import { skyFor, type Sky } from "@/lib/weather";
import type { Place } from "@/lib/workspace";

const ICONS: Record<Sky["kind"], typeof Sun> = {
  clear: Sun, night: Moon, cloudy: Cloud, fog: CloudFog, rain: CloudRain, snow: CloudSnow, storm: CloudLightning,
};

function Decor({ kind }: { kind: Sky["kind"] }) {
  return (
    <div aria-hidden="true" className="absolute inset-0 overflow-hidden">
      {kind === "clear" && <div className="sky-orb -right-10 -top-14 size-64" style={{ background: "radial-gradient(circle, #fff6d6 0%, rgba(255,214,120,0.85) 38%, rgba(255,214,120,0) 70%)", animation: "var(--animate-float)" }} />}
      {kind === "night" && (<>
        <div className="sky-stars" />
        <div className="sky-orb right-10 top-8 size-20" style={{ background: "radial-gradient(circle at 35% 35%, #fffdf0, #d8dcec 70%)", boxShadow: "0 0 50px rgba(220,230,255,0.45)" }} />
      </>)}
      {(kind === "cloudy" || kind === "fog" || kind === "rain" || kind === "storm") && (<>
        <div className="sky-cloud -left-10 top-2 h-24 w-72" />
        <div className="sky-cloud right-0 top-10 h-28 w-80" style={{ animationDuration: "30s", animationDelay: "-9s" }} />
      </>)}
      {(kind === "rain" || kind === "storm") && <div className="sky-rain" />}
      {kind === "snow" && <div className="sky-snow" />}
    </div>
  );
}

export function SkyHero({
  place, weather, saved, onSave, saveError,
}: { place: Place; weather: CurrentWeather; saved: boolean; onSave: () => void; saveError: string | null }) {
  const sky = skyFor(weather.weather_code, weather.is_day !== 0);
  const Icon = ICONS[sky.kind];
  const text = sky.dark ? "text-white" : "text-[#10302b]";
  const sub = sky.dark ? "text-white/80" : "text-[#10302b]/75";
  const pill = sky.dark ? "bg-white/15 border-white/25 text-white hover:bg-white/25" : "bg-white/55 border-white/70 text-[#10302b] hover:bg-white/80";

  return (
    <section aria-label={`Current weather in ${place.name}`} className={`relative isolate overflow-hidden rounded-3xl p-6 shadow-xl sm:p-9 ${text}`}
      style={{ background: sky.gradient }}>
      <Decor kind={sky.kind} />
      <div className="relative flex flex-wrap items-start justify-between gap-6">
        <div>
          {place.isCurrent && (
            <p className={`mb-3 inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold backdrop-blur ${pill}`}>
              <Locate size={13} aria-hidden /> Your location
            </p>
          )}
          <h2 className="text-[1.9rem] sm:text-4xl">{place.name}{place.country ? `, ${place.country}` : ""}</h2>
          <p className={`mt-1 flex items-center gap-2 text-lg ${sub}`}><Icon size={20} aria-hidden /> {weather.weather_description}</p>
        </div>
        <div className="flex flex-col items-end">
          <p className="num font-display text-[5.5rem] leading-none sm:text-[7rem]">{Math.round(weather.temperature_2m)}<span className="align-top text-[0.45em]">°C</span></p>
          <p className={`mt-1 ${sub}`}>Feels like <span className="num">{Math.round(weather.apparent_temperature)}°</span></p>
        </div>
      </div>
      <div className="relative mt-7 flex flex-wrap gap-2.5">
        <button type="button" onClick={onSave} disabled={saved} className={`flex items-center gap-2 rounded-xl border px-4 py-2.5 text-sm font-semibold backdrop-blur transition disabled:opacity-70 ${pill}`}>
          {saved ? <BookmarkCheck size={16} aria-hidden /> : <Bookmark size={16} aria-hidden />} {saved ? "Saved" : "Save place"}
        </button>
        <Link href="/chat" className={`flex items-center gap-2 rounded-xl border px-4 py-2.5 text-sm font-semibold backdrop-blur transition ${pill}`}>
          <MessageSquare size={16} aria-hidden /> Ask about {place.name}
        </Link>
      </div>
      {saveError && <p role="alert" className="relative mt-3 text-sm font-medium">{saveError}</p>}
    </section>
  );
}
