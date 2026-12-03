import { describe, expect, it } from "vitest";
import { compass, guidance, skyFor, uvBand } from "./weather";

describe("skyFor", () => {
  it("is bright for a clear day and dark for a clear night", () => {
    expect(skyFor(0, true)).toMatchObject({ kind: "clear", dark: false });
    expect(skyFor(0, false)).toMatchObject({ kind: "night", dark: true });
  });
  it("maps WMO ranges", () => {
    expect(skyFor(3, true).kind).toBe("cloudy");
    expect(skyFor(45, true).kind).toBe("fog");
    expect(skyFor(63, true).kind).toBe("rain");
    expect(skyFor(81, false).kind).toBe("rain");
    expect(skyFor(75, true).kind).toBe("snow");
    expect(skyFor(96, true).kind).toBe("storm");
  });
});

describe("compass", () => {
  it("names the eight directions and wraps around", () => {
    expect(compass(0)).toBe("N");
    expect(compass(90)).toBe("E");
    expect(compass(225)).toBe("SW");
    expect(compass(359)).toBe("N");
    expect(compass(-45)).toBe("NW");
  });
});

describe("uvBand", () => {
  it("uses the standard category edges", () => {
    expect(uvBand(2.9).label).toBe("Low");
    expect(uvBand(3).label).toBe("Moderate");
    expect(uvBand(6).label).toBe("High");
    expect(uvBand(8).label).toBe("Very high");
    expect(uvBand(11).label).toBe("Extreme");
  });
});

describe("guidance", () => {
  it("gives clear-air reassurance for Good PM2.5", () => {
    const tips = guidance({ pm25Status: "Good", uv: 1, isDay: true, feelsLike: 22 });
    expect(tips.map((t) => t.id)).toEqual(["air"]);
    expect(tips[0].level).toBe("info");
  });
  it("escalates for unhealthy air and mentions the N95 for very unhealthy", () => {
    expect(guidance({ pm25Status: "Unhealthy" })[0].level).toBe("warning");
    expect(guidance({ pm25Status: "Very Unhealthy" })[0].body).toContain("N95");
  });
  it("skips UV advice at night or when low", () => {
    expect(guidance({ uv: 9, isDay: false })).toEqual([]);
    expect(guidance({ uv: 2, isDay: true })).toEqual([]);
  });
  it("flags heat by feels-like temperature", () => {
    expect(guidance({ feelsLike: 36 })[0]).toMatchObject({ id: "heat", level: "caution" });
    expect(guidance({ feelsLike: 43 })[0]).toMatchObject({ id: "heat", level: "warning" });
    expect(guidance({ feelsLike: 28 })).toEqual([]);
  });
  it("ignores missing data", () => {
    expect(guidance({ pm25Status: "N/A", uv: null, feelsLike: null })).toEqual([]);
  });
});
