"use client";

import { Bookmark, BookmarkCheck, MessageSquare, Search } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { CurrentAirQuality, CurrentWeather, GeoResult, HourlyAirQuality, HourlyWeather } from "@/lib/types";
import { type Place, placeFromGeo, useWorkspace } from "@/lib/workspace";
import { AirBand } from "./AirBand";
import { TrendChart } from "./TrendChart";

interface Readings {
  weather: CurrentWeather;
  air: CurrentAirQuality | null;
  hourlyWeather: HourlyWeather | null;
  hourlyAir: HourlyAirQuality | null;
}

const compass = (deg: number) => ["N", "NE", "E", "SE", "S", "SW", "W", "NW"][Math.round(deg / 45) % 8];
const fmt = (v: number | null | undefined, digits = 1) => (v === null || v === undefined ? "—" : v.toFixed(digits));

async function loadReadings(p: Place): Promise<Readings> {
  const q = `lat=${p.latitude}&lon=${p.longitude}`;
  const [weather, air, hourlyWeather, hourlyAir] = await Promise.allSettled([
    api<CurrentWeather>(`/api/weather/current?${q}`),
    api<CurrentAirQuality>(`/api/air-quality/current?${q}`),
    api<HourlyWeather>(`/api/weather/hourly?${q}`),
    api<HourlyAirQuality>(`/api/air-quality/hourly?${q}`),
  ]);
  if (weather.status === "rejected") throw weather.reason;
  const ok = <T,>(r: PromiseSettledResult<T>) => (r.status === "fulfilled" ? r.value : null);
  return { weather: weather.value, air: ok(air), hourlyWeather: ok(hourlyWeather), hourlyAir: ok(hourlyAir) };
}

export function DashboardView() {
  const { selected, select, saved, savePlace } = useWorkspace();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<GeoResult | null>(null);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [searching, setSearching] = useState(false);
  const [result, setResult] = useState<{ key: string; data: Readings | null; error: string | null } | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);

  const key = selected ? `${selected.latitude},${selected.longitude}` : null;
  // Loading is derived: we have a place but no result for it yet.
  const loading = key !== null && result?.key !== key;
  const data = result?.key === key ? result.data : null;
  const loadError = result?.key === key ? result.error : null;

  useEffect(() => {
    if (!selected || key === null) return;
    let cancelled = false;
    loadReadings(selected)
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
      setResults(geo);
      select(placeFromGeo(geo));
    } catch (err) {
      setResults(null);
      setSearchError(err instanceof Error ? err.message : "Search failed.");
    } finally {
      setSearching(false);
    }
  }

  const isSaved = !!selected && saved.some((s) => s.latitude === selected.latitude && s.longitude === selected.longitude);
  const w = data?.weather;
  const air = data?.air;

  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-8">
      <h1 className="text-[2.25rem]">Live conditions</h1>
      <p className="mt-2 text-muted">Current weather and air quality for any city, from Open-Meteo.</p>

      <form onSubmit={search} className="mt-6 flex max-w-lg gap-2">
        <label htmlFor="city" className="sr-only">City</label>
        <input id="city" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search a city, e.g. Bengaluru"
          className="flex-1 rounded-md border border-line bg-surface px-3 py-2.5 placeholder:text-muted/70 focus:border-primary" />
        <button type="submit" disabled={searching}
          className="flex items-center gap-2 rounded-md bg-primary px-4 py-2.5 font-medium text-on-primary hover:bg-primary-hover disabled:opacity-60">
          <Search size={16} aria-hidden /> {searching ? "Searching" : "Search"}
        </button>
      </form>
      <p role="alert" className="mt-2 min-h-6 text-sm text-danger">{searchError}</p>
      {results && <p className="text-sm text-muted">Showing {results.display_name}</p>}

      {!selected && !loading && (
        <p className="mt-10 max-w-md text-muted">Search for a city to see today’s temperature, wind and air quality, with the next 24 hours charted.</p>
      )}
      {loading && <p role="status" className="mt-10 text-muted">Reading the sky over {selected?.name}…</p>}
      {loadError && <p role="alert" className="mt-10 text-danger">{loadError}</p>}

      {selected && w && !loading && (
        <div className="mt-8">
          <div className="flex flex-wrap items-end justify-between gap-4 border-b border-line pb-6">
            <div>
              <h2 className="text-[1.625rem]">{selected.name}{selected.country ? `, ${selected.country}` : ""}</h2>
              <p className="mt-1 flex items-baseline gap-3">
                <span className="num font-display text-[3.25rem] leading-none">{fmt(w.temperature_2m, 0)}°</span>
                <span className="text-lg text-muted">{w.weather_description}</span>
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button type="button" disabled={isSaved}
                onClick={async () => { setSaveError(null); try { await savePlace(selected); } catch (e) { setSaveError(e instanceof Error ? e.message : "Could not save."); } }}
                className="flex items-center gap-2 rounded-md border border-line px-3.5 py-2 text-sm font-medium hover:border-ink disabled:opacity-60">
                {isSaved ? <BookmarkCheck size={16} aria-hidden /> : <Bookmark size={16} aria-hidden />}
                {isSaved ? "Saved" : "Save place"}
              </button>
              <Link href="/chat" className="flex items-center gap-2 rounded-md bg-primary px-3.5 py-2 text-sm font-medium text-on-primary hover:bg-primary-hover">
                <MessageSquare size={16} aria-hidden /> Ask about {selected.name}
              </Link>
            </div>
          </div>
          {saveError && <p role="alert" className="mt-2 text-sm text-danger">{saveError}</p>}

          <dl className="num grid grid-cols-2 gap-x-6 gap-y-5 border-b border-line py-6 sm:grid-cols-4">
            {[
              ["Feels like", `${fmt(w.apparent_temperature, 0)}°C`],
              ["Humidity", `${w.relative_humidity_2m}%`],
              ["Wind", `${fmt(w.wind_speed_10m, 0)} km/h ${compass(w.wind_direction_10m)}`],
              ["Pressure", `${fmt(w.surface_pressure, 0)} hPa`],
            ].map(([k, v]) => (
              <div key={k}>
                <dt className="text-sm text-muted">{k}</dt>
                <dd className="font-display text-2xl">{v}</dd>
              </div>
            ))}
          </dl>

          <section aria-labelledby="aq-h" className="border-b border-line py-6">
            <h2 id="aq-h" className="mb-4 text-[1.625rem]">Air quality</h2>
            {air ? (
              <div className="grid gap-8 sm:grid-cols-2">
                <div>
                  <p className="text-sm text-muted">PM2.5 (fine particles)</p>
                  <p className="num font-display text-3xl">{fmt(air.pm2_5)} <span className="text-base text-muted">µg/m³</span></p>
                  <div className="mt-3"><AirBand status={air.pm2_5_status} /></div>
                </div>
                <div>
                  <p className="text-sm text-muted">PM10 (coarse particles)</p>
                  <p className="num font-display text-3xl">{fmt(air.pm10)} <span className="text-base text-muted">µg/m³</span></p>
                  <div className="mt-3"><AirBand status={air.pm10_status} /></div>
                </div>
              </div>
            ) : (
              <p className="text-muted">Air-quality readings are unavailable for this location right now.</p>
            )}
          </section>

          <section aria-label="24-hour trends" className="grid gap-10 py-8 md:grid-cols-2">
            {data?.hourlyWeather && (
              <TrendChart title="Temperature" unit="°C" times={data.hourlyWeather.times} values={data.hourlyWeather.temperature} />
            )}
            {data?.hourlyAir && (
              <TrendChart title="PM2.5" unit="µg/m³" times={data.hourlyAir.times} values={data.hourlyAir.pm2_5}
                color="var(--accent)" reference={{ value: 15, label: "WHO 24 h guideline" }} />
            )}
          </section>
        </div>
      )}
    </div>
  );
}
