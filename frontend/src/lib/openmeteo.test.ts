import { afterEach, describe, expect, it, vi } from "vitest";
import {
  band, clearMemo, describeWeather, memoise, shapeCurrentAir, shapeCurrentWeather, shapeHourlyAir, shapeHourlyWeather,
} from "./openmeteo";

afterEach(() => { clearMemo(); vi.restoreAllMocks(); });

describe("describeWeather", () => {
  it("names WMO codes and tolerates unknown ones", () => {
    expect(describeWeather(0)).toBe("Clear sky");
    expect(describeWeather(95)).toBe("Thunderstorm");
    expect(describeWeather(1234)).toBe("Unknown");
  });
});

describe("band (WHO-based, same cut-offs as the backend)", () => {
  it("places PM2.5 and PM10 on the six bands", () => {
    expect(band(4.9, [[5, "Good"], [Infinity, "Other"]])).toBe("Good");
  });
  it("handles missing values", () => expect(band(null, [[5, "Good"]])).toBe("N/A"));
});

describe("shapeCurrentWeather", () => {
  const json = { current: { temperature_2m: 28.4, apparent_temperature: 30.9, relative_humidity_2m: 71, wind_speed_10m: 19.3,
    wind_direction_10m: 60, weather_code: 2, surface_pressure: 1012, precipitation: 0, uv_index: 3.2, is_day: 1 } };
  it("maps fields and adds the description", () => {
    expect(shapeCurrentWeather(json)).toMatchObject({ temperature_2m: 28.4, weather_description: "Partly cloudy", uv_index: 3.2, is_day: 1 });
  });
  it("fills optional fields with null", () => {
    expect(shapeCurrentWeather({ current: { ...json.current, uv_index: undefined, is_day: undefined } })).toMatchObject({ uv_index: null, is_day: null });
  });
  it("rejects an empty response", () => expect(() => shapeCurrentWeather({})).toThrow());
});

describe("shapeCurrentAir", () => {
  it("adds the WHO band for PM2.5 and PM10", () => {
    const air = shapeCurrentAir({ current: { pm2_5: 17.6, pm10: 25.6, ozone: 85, nitrogen_dioxide: 2.5, sulphur_dioxide: 3.2, carbon_monoxide: 208 } });
    expect(air.pm2_5_status).toBe("Unhealthy for Sensitive Groups");
    expect(air.pm10_status).toBe("Moderate");
    expect(air.ozone).toBe(85);
  });
  it("reports N/A when a pollutant is missing", () => {
    expect(shapeCurrentAir({ current: { pm2_5: null } })).toMatchObject({ pm2_5: null, pm2_5_status: "N/A" });
  });
});

describe("hourly shaping", () => {
  const time = Array.from({ length: 48 }, (_, i) => `2026-12-03T${String(i % 24).padStart(2, "0")}:00`);
  it("keeps the first 24 hours of weather", () => {
    const out = shapeHourlyWeather({ hourly: { time, temperature_2m: time.map((_, i) => i), relative_humidity_2m: time.map(() => 50), wind_speed_10m: time.map(() => 5) } });
    expect(out.times).toHaveLength(24);
    expect(out.temperature[23]).toBe(23);
  });
  it("keeps the first 24 hours of air quality with the backend's key names", () => {
    const out = shapeHourlyAir({ hourly: { time, pm2_5: time.map(() => 9), pm10: [], ozone: [], nitrogen_dioxide: time.map(() => 2) } });
    expect(out.pm2_5).toHaveLength(24);
    expect(Object.keys(out)).toEqual(expect.arrayContaining(["times", "pm2_5", "pm10", "ozone", "no2", "carbon_monoxide", "sulphur_dioxide"]));
  });
  it("rejects a response without hourly data", () => {
    expect(() => shapeHourlyWeather({})).toThrow();
    expect(() => shapeHourlyAir({})).toThrow();
  });
});

describe("memoise", () => {
  it("shares one request between callers and does not repeat it within the window", async () => {
    const fn = vi.fn().mockResolvedValue("x");
    const [a, b] = await Promise.all([memoise("k", 1000, fn), memoise("k", 1000, fn)]);
    expect([a, b]).toEqual(["x", "x"]);
    expect(await memoise("k", 1000, fn)).toBe("x");
    expect(fn).toHaveBeenCalledTimes(1);
  });
  it("asks again after the window", async () => {
    const fn = vi.fn().mockResolvedValue("x");
    const now = vi.spyOn(Date, "now").mockReturnValue(1000);
    await memoise("k", 500, fn);
    now.mockReturnValue(1600);
    await memoise("k", 500, fn);
    expect(fn).toHaveBeenCalledTimes(2);
  });
  it("never remembers a failure", async () => {
    const fn = vi.fn().mockRejectedValueOnce(new Error("429")).mockResolvedValueOnce("ok");
    await expect(memoise("k", 1000, fn)).rejects.toThrow("429");
    expect(await memoise("k", 1000, fn)).toBe("ok");
  });
});
