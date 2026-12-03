"use client";

import { Loader2, Locate, Search } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { CurrentAirQuality, CurrentWeather, GeoResult, HourlyAirQuality, HourlyWeather } from "@/lib/types";
import { getCurrentAir, getCurrentWeather, getHourlyAir, getHourlyWeather } from "@/lib/openmeteo";
import { guidance } from "@/lib/weather";
import { type Place, placeFromGeo, useWorkspace } from "@/lib/workspace";
import { Aurora } from "./Aurora";
import { AirPanel } from "./dashboard/AirPanel";
import { Guidance } from "./dashboard/Guidance";
import { Metrics } from "./dashboard/Metrics";
import { PlaceCards } from "./dashboard/PlaceCards";
import { SkyHero } from "./dashboard/SkyHero";
import { Reveal } from "./motion";
import { TrendChart } from "./TrendChart";

interface Readings {
  weather: CurrentWeather;
  air: CurrentAirQuality | null;
  hourlyWeather: HourlyWeather | null;
  hourlyAir: HourlyAirQuality | null;
}

async function loadReadings(p: Place): Promise<Readings> {
  const { latitude: lat, longitude: lon } = p;
  // Fetched from the browser (see lib/openmeteo.ts), so each visitor uses their own request allowance.
  const [weather, air, hourlyWeather, hourlyAir] = await Promise.allSettled([
    getCurrentWeather(lat, lon),
    getCurrentAir(lat, lon),
    getHourlyWeather(lat, lon),
    getHourlyAir(lat, lon),
  ]);
  if (weather.status === "rejected") throw weather.reason;
  const ok = <T,>(r: PromiseSettledResult<T>) => (r.status === "fulfilled" ? r.value : null);
  return { weather: weather.value, air: ok(air), hourlyWeather: ok(hourlyWeather), hourlyAir: ok(hourlyAir) };
}

const Section = ({ id, title, children }: { id: string; title: string; children: React.ReactNode }) => (
  <section aria-labelledby={id} className="mt-12">
    <Reveal><h2 id={id} className="mb-5 text-[1.75rem]">{title}</h2></Reveal>
    {children}
  </section>
);

export function DashboardView() {
  const { active, selected, select, saved, savePlace, current, locating, locateError, locate } = useWorkspace();
  const [query, setQuery] = useState("");
  const [searchError, setSearchError] = useState<string | null>(null);
  const [searching, setSearching] = useState(false);
  const [result, setResult] = useState<{ key: string; data: Readings | null; error: string | null } | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);

  // Read the device location by default, unless the user has chosen a place themselves.
  useEffect(() => {
    if (selected) return;
    const id = setTimeout(locate, 0);
    return () => clearTimeout(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const key = active ? `${active.latitude},${active.longitude}` : null;
  const loading = key !== null && result?.key !== key;
  const data = result?.key === key ? result.data : null;
  const loadError = result?.key === key ? result.error : null;

  useEffect(() => {
    if (!active || key === null) return;
    let cancelled = false;
    loadReadings(active)
      .then((r) => { if (!cancelled) setResult({ key, data: r, error: null }); })
      .catch((e: Error) => { if (!cancelled) setResult({ key, data: null, error: e.message }); });
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  async function search(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    setSearching(true);
    setSearchError(null);
    try {
      const geo = await api<GeoResult>(`/api/geocode?city=${encodeURIComponent(query.trim())}`);
      select(placeFromGeo(geo));
      setQuery("");
    } catch (err) {
      setSearchError(err instanceof Error ? err.message : "Search failed.");
    } finally {
      setSearching(false);
    }
  }

  const isSaved = !!active && saved.some((s) => s.latitude === active.latitude && s.longitude === active.longitude);
  const w = data?.weather;
  const air = data?.air;
  const tips = w
    ? guidance({
        pm25Status: air?.pm2_5_status, uv: w.uv_index, isDay: w.is_day !== 0,
        feelsLike: w.apparent_temperature, precipitation: w.precipitation, windKmh: w.wind_speed_10m,
      })
    : [];

  return (
    <div className="relative isolate">
      <Aurora />
      <div className="mx-auto max-w-5xl px-4 py-8 sm:px-8">
        <h1 className="rise text-[2.5rem] sm:text-5xl">Live conditions</h1>
        <p className="rise mt-2 text-muted" style={{ ["--d" as string]: "80ms" }}>Weather and air quality where you are, or anywhere you search.</p>

        <div className="rise mt-6 flex flex-wrap items-center gap-3" style={{ ["--d" as string]: "160ms" }}>
          <form onSubmit={search} className="flex min-w-0 basis-full gap-2 sm:flex-1 sm:basis-auto sm:max-w-md">
            <label htmlFor="city" className="sr-only">Search a city</label>
            <input id="city" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search a city, e.g. Bengaluru"
              className="min-w-0 flex-1 rounded-xl border border-line bg-white px-4 py-3 placeholder:text-muted/70 focus:border-primary" />
            <button type="submit" disabled={searching} className="btn btn-primary px-4" aria-label="Search">
              {searching ? <Loader2 size={17} className="animate-spin" aria-hidden /> : <Search size={17} aria-hidden />}
            </button>
          </form>
          <button type="button" disabled={locating} className="btn btn-ghost"
            onClick={() => { select(null); locate(); }}>
            {locating ? <Loader2 size={16} className="animate-spin" aria-hidden /> : <Locate size={16} aria-hidden />}
            {locating ? "Locating…" : "Use my location"}
          </button>
        </div>
        <p role="alert" className="mt-2 min-h-6 text-sm text-danger">{searchError ?? (!active ? locateError : null)}</p>

        {!active && !loading && !locating && (
          <p className="mt-6 max-w-md text-muted">
            Search for a city, or allow location access to see today’s temperature, wind, UV and air quality where you are.
          </p>
        )}
        {!active && locating && (
          <p role="status" className="mt-6 flex items-center gap-2 text-muted"><Loader2 size={16} className="animate-spin" aria-hidden /> Finding your location…</p>
        )}
        {active && loading && (
          <div role="status" aria-label="Loading readings" className="mt-4 space-y-4">
            <div className="shimmer h-56 rounded-3xl" /><div className="grid grid-cols-3 gap-3"><div className="shimmer h-24 rounded-2xl" /><div className="shimmer h-24 rounded-2xl" /><div className="shimmer h-24 rounded-2xl" /></div>
          </div>
        )}
        {loadError && <p role="alert" className="mt-6 text-danger">{loadError}</p>}
        {locateError && active && !active.isCurrent && !current && <p className="mt-2 text-sm text-muted">{locateError}</p>}

        {active && w && !loading && (
          <div className="mt-4">
            <div className="rise">
              <SkyHero place={active} weather={w} saved={isSaved}
                saveError={saveError}
                onSave={async () => { setSaveError(null); try { await savePlace(active); } catch (e) { setSaveError(e instanceof Error ? e.message : "Could not save."); } }} />
            </div>

            <div className="mt-5"><Metrics w={w} /></div>

            <Section id="air-h" title="Air quality"><AirPanel air={air ?? null} /></Section>
            <Section id="guide-h" title="What this means for you">
              <Guidance tips={tips} place={active.name} pm25={typeof air?.pm2_5 === "number" ? air.pm2_5 : null} />
            </Section>

            {saved.length > 0 && (
              <Section id="places-h" title="Your places">
                <PlaceCards places={saved} active={active} onPick={(p) => select({ name: p.name, country: p.country, latitude: p.latitude, longitude: p.longitude })} />
              </Section>
            )}

            <Section id="trend-h" title="The next 24 hours">
              <div className="grid gap-10 md:grid-cols-2">
                {data?.hourlyWeather && <TrendChart title="Temperature" unit="°C" times={data.hourlyWeather.times} values={data.hourlyWeather.temperature} />}
                {data?.hourlyAir && <TrendChart title="PM2.5" unit="µg/m³" times={data.hourlyAir.times} values={data.hourlyAir.pm2_5}
                  color="var(--accent)" reference={{ value: 15, label: "WHO 24 h guideline" }} />}
              </div>
            </Section>
          </div>
        )}
      </div>
    </div>
  );
}
