/**
 * Live weather and air quality, fetched straight from Open-Meteo in the visitor's browser.
 *
 * Why: Open-Meteo's free tier limits requests per IP address. A free cloud server shares its address
 * with many other apps and was getting "429 Too Many Requests", so every visitor lost their weather.
 * From the browser each person has their own allowance. If the direct call fails (blocked, offline),
 * the same data is requested from our server, which caches it.
 *
 * The shaping functions are pure and tested; they mirror what the backend returns.
 */

import { api } from "./api";
import type { CurrentAirQuality, CurrentWeather, HourlyAirQuality, HourlyWeather } from "./types";

const WEATHER_URL = "https://api.open-meteo.com/v1/forecast";
const AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality";

// WMO weather interpretation codes: https://open-meteo.com/en/docs
const WMO: Record<number, string> = {
  0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast", 45: "Fog", 48: "Icy fog",
  51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle", 61: "Slight rain", 63: "Moderate rain",
  65: "Heavy rain", 71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow", 77: "Snow grains",
  80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
  85: "Slight snow showers", 86: "Heavy snow showers", 95: "Thunderstorm",
  96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail",
};
export const describeWeather = (code: number): string => WMO[code] ?? "Unknown";

// WHO 2021 based bands, identical to backend/app/services/air_quality_api.py
const PM25: Array<[number, string]> = [
  [5, "Good"], [15, "Moderate"], [25, "Unhealthy for Sensitive Groups"], [35, "Unhealthy"], [75, "Very Unhealthy"], [Infinity, "Hazardous"],
];
const PM10: Array<[number, string]> = [
  [15, "Good"], [45, "Moderate"], [75, "Unhealthy for Sensitive Groups"], [100, "Unhealthy"], [200, "Very Unhealthy"], [Infinity, "Hazardous"],
];
export function band(value: number | null | undefined, table: Array<[number, string]>): string {
  if (value === null || value === undefined) return "N/A";
  return table.find(([limit]) => value <= limit)?.[1] ?? "Hazardous";
}

// About 1 km. Matches the server and avoids sending anyone's exact position to a third party.
const round2 = (n: number) => Math.round(n * 100) / 100;

type Json = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

export function shapeCurrentWeather(json: Json): CurrentWeather {
  const c = json?.current;
  if (!c) throw new Error("Weather response had no current data.");
  const code = c.weather_code ?? -1;
  return {
    temperature_2m: c.temperature_2m, apparent_temperature: c.apparent_temperature,
    relative_humidity_2m: c.relative_humidity_2m, wind_speed_10m: c.wind_speed_10m,
    wind_direction_10m: c.wind_direction_10m, weather_code: code, weather_description: describeWeather(code),
    surface_pressure: c.surface_pressure, precipitation: c.precipitation,
    uv_index: c.uv_index ?? null, is_day: c.is_day ?? null,
  };
}

export function shapeCurrentAir(json: Json): CurrentAirQuality {
  const c = json?.current;
  if (!c) throw new Error("Air quality response had no current data.");
  return {
    pm2_5: c.pm2_5 ?? null, pm10: c.pm10 ?? null, carbon_monoxide: c.carbon_monoxide ?? null,
    nitrogen_dioxide: c.nitrogen_dioxide ?? null, sulphur_dioxide: c.sulphur_dioxide ?? null, ozone: c.ozone ?? null,
    pm2_5_status: band(c.pm2_5, PM25), pm10_status: band(c.pm10, PM10),
  };
}

export function shapeHourlyWeather(json: Json, hours = 24): HourlyWeather {
  const h = json?.hourly;
  if (!h?.time) throw new Error("Weather response had no hourly data.");
  return {
    times: h.time.slice(0, hours), temperature: (h.temperature_2m ?? []).slice(0, hours),
    humidity: (h.relative_humidity_2m ?? []).slice(0, hours), wind_speed: (h.wind_speed_10m ?? []).slice(0, hours),
  };
}

export function shapeHourlyAir(json: Json, hours = 24): HourlyAirQuality {
  const h = json?.hourly;
  if (!h?.time) throw new Error("Air quality response had no hourly data.");
  const cut = (k: string) => (h[k] ?? []).slice(0, hours);
  return {
    times: h.time.slice(0, hours), pm2_5: cut("pm2_5"), pm10: cut("pm10"), ozone: cut("ozone"),
    no2: cut("nitrogen_dioxide"), carbon_monoxide: cut("carbon_monoxide"), sulphur_dioxide: cut("sulphur_dioxide"),
  };
}

async function getJson(url: string, timeoutMs = 8000): Promise<Json> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(url, { signal: controller.signal });
    if (!res.ok) throw new Error(`Open-Meteo answered HTTP ${res.status}`);
    return await res.json();
  } finally {
    clearTimeout(timer);
  }
}

/** Try the browser first, then our server. */
async function browserThenServer<T>(direct: () => Promise<T>, server: () => Promise<T>): Promise<T> {
  try {
    return await direct();
  } catch {
    return server();
  }
}

// Share results between components (sidebar chip, dashboard, place cards) for a few minutes.
const memo = new Map<string, { at: number; value: Promise<unknown> }>();
export function memoise<T>(key: string, ttlMs: number, fn: () => Promise<T>): Promise<T> {
  const hit = memo.get(key);
  if (hit && Date.now() - hit.at < ttlMs) return hit.value as Promise<T>;
  const value = fn().catch((err) => {
    memo.delete(key); // never remember a failure
    throw err;
  });
  memo.set(key, { at: Date.now(), value });
  return value;
}
export const clearMemo = () => memo.clear();

const q = (lat: number, lon: number) => `latitude=${round2(lat)}&longitude=${round2(lon)}`;
const server = (lat: number, lon: number) => `lat=${round2(lat)}&lon=${round2(lon)}`;
const key = (name: string, lat: number, lon: number) => `${name}:${round2(lat)},${round2(lon)}`;

export const getCurrentWeather = (lat: number, lon: number) =>
  memoise(key("w", lat, lon), 5 * 60_000, () =>
    browserThenServer(
      async () =>
        shapeCurrentWeather(
          await getJson(
            `${WEATHER_URL}?${q(lat, lon)}&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,surface_pressure,wind_speed_10m,wind_direction_10m,uv_index,is_day&wind_speed_unit=kmh&timezone=auto`,
          ),
        ),
      () => api<CurrentWeather>(`/api/weather/current?${server(lat, lon)}`),
    ),
  );

export const getHourlyWeather = (lat: number, lon: number) =>
  memoise(key("wh", lat, lon), 10 * 60_000, () =>
    browserThenServer(
      async () =>
        shapeHourlyWeather(
          await getJson(`${WEATHER_URL}?${q(lat, lon)}&hourly=temperature_2m,relative_humidity_2m,wind_speed_10m&wind_speed_unit=kmh&timezone=auto&forecast_days=2`),
        ),
      () => api<HourlyWeather>(`/api/weather/hourly?${server(lat, lon)}`),
    ),
  );

export const getCurrentAir = (lat: number, lon: number) =>
  memoise(key("a", lat, lon), 5 * 60_000, () =>
    browserThenServer(
      async () =>
        shapeCurrentAir(
          await getJson(`${AIR_URL}?${q(lat, lon)}&current=pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone&timezone=auto`),
        ),
      () => api<CurrentAirQuality>(`/api/air-quality/current?${server(lat, lon)}`),
    ),
  );

export const getHourlyAir = (lat: number, lon: number) =>
  memoise(key("ah", lat, lon), 10 * 60_000, () =>
    browserThenServer(
      async () =>
        shapeHourlyAir(
          await getJson(`${AIR_URL}?${q(lat, lon)}&hourly=pm2_5,pm10,ozone,nitrogen_dioxide,carbon_monoxide,sulphur_dioxide&timezone=auto&forecast_days=2`),
        ),
      () => api<HourlyAirQuality>(`/api/air-quality/hourly?${server(lat, lon)}`),
    ),
  );
