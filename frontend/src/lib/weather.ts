/** Pure helpers that turn raw readings into display decisions. No React, easy to test. */

export interface Sky {
  /** CSS background for the hero card. */
  gradient: string;
  /** True when the sky is dark enough that text should be light. */
  dark: boolean;
  kind: "clear" | "night" | "cloudy" | "fog" | "rain" | "snow" | "storm";
}

/** WMO weather codes: https://open-meteo.com/en/docs (weather_code). */
export function skyFor(code: number, isDay: boolean): Sky {
  if (code >= 95) return { kind: "storm", dark: true, gradient: "linear-gradient(135deg,#2f3752,#5d5478)" };
  if ((code >= 71 && code <= 77) || code === 85 || code === 86)
    return { kind: "snow", dark: false, gradient: "linear-gradient(135deg,#b9cddb,#e6eef3)" };
  if ((code >= 51 && code <= 67) || (code >= 80 && code <= 82))
    return isDay
      ? { kind: "rain", dark: true, gradient: "linear-gradient(135deg,#3f6178,#7898ad)" }
      : { kind: "rain", dark: true, gradient: "linear-gradient(135deg,#16283a,#2a4358)" };
  if (code === 45 || code === 48) return { kind: "fog", dark: false, gradient: "linear-gradient(135deg,#aab8bf,#d9e0e3)" };
  if (code === 2 || code === 3)
    return isDay
      ? { kind: "cloudy", dark: false, gradient: "linear-gradient(135deg,#9db4c2,#d3dde3)" }
      : { kind: "cloudy", dark: true, gradient: "linear-gradient(135deg,#1e2d3b,#37495b)" };
  return isDay
    ? { kind: "clear", dark: false, gradient: "linear-gradient(135deg,#7dbbe0,#b7dcee 55%,#f6dcae)" }
    : { kind: "night", dark: true, gradient: "linear-gradient(135deg,#0d2240,#1c3c63)" };
}

export function compass(deg: number): string {
  return ["N", "NE", "E", "SE", "S", "SW", "W", "NW"][Math.round(((deg % 360) + 360) % 360 / 45) % 8];
}

export interface UvBand { label: string; advice: string }

/** Standard WHO / WMO UV index categories. */
export function uvBand(uv: number): UvBand {
  if (uv < 3) return { label: "Low", advice: "No protection needed for most people." };
  if (uv < 6) return { label: "Moderate", advice: "Wear sunscreen and sunglasses, and seek shade around midday." };
  if (uv < 8) return { label: "High", advice: "Cover up, use SPF 30+ and limit time in the midday sun." };
  if (uv < 11) return { label: "Very high", advice: "Extra protection needed. Avoid the sun in the middle of the day." };
  return { label: "Extreme", advice: "Avoid being outside around midday; unprotected skin burns in minutes." };
}

export type Level = "info" | "caution" | "warning";
export interface Tip { id: string; level: Level; title: string; body: string }

// Mirrors the protective measures in the knowledge base (data/air_quality.txt).
const AIR: Record<string, { level: Level; body: string }> = {
  Good: { level: "info", body: "The air is clean. A good day for outdoor exercise." },
  Moderate: { level: "info", body: "Acceptable for most people. Unusually sensitive people may want to take it easier outdoors." },
  "Unhealthy for Sensitive Groups": { level: "caution", body: "Children, older adults and people with asthma or heart conditions should reduce strenuous outdoor activity." },
  Unhealthy: { level: "warning", body: "Everyone should cut back on strenuous outdoor exercise. Keep windows closed and consider a HEPA air purifier indoors." },
  "Very Unhealthy": { level: "warning", body: "Avoid outdoor exertion. If you must go out, a properly fitted N95 respirator helps." },
  Hazardous: { level: "warning", body: "Stay indoors with windows closed and use a HEPA purifier. Wear an N95 respirator if you go outside." },
};

export interface Inputs {
  pm25Status?: string | null;
  uv?: number | null;
  isDay?: boolean;
  feelsLike?: number | null;
  precipitation?: number | null;
  windKmh?: number | null;
}

/** General, non-medical guidance derived from current readings. */
export function guidance(i: Inputs): Tip[] {
  const tips: Tip[] = [];

  const air = i.pm25Status ? AIR[i.pm25Status] : undefined;
  if (air) tips.push({ id: "air", level: air.level, title: `Air quality: ${i.pm25Status}`, body: air.body });

  if (i.isDay !== false && typeof i.uv === "number" && i.uv >= 3) {
    const band = uvBand(i.uv);
    tips.push({ id: "uv", level: i.uv >= 8 ? "warning" : "caution", title: `UV index ${band.label.toLowerCase()}`, body: band.advice });
  }

  if (typeof i.feelsLike === "number") {
    if (i.feelsLike >= 41)
      tips.push({ id: "heat", level: "warning", title: "Dangerous heat", body: "Heatstroke is a real risk. Stay in cool places, drink water often and avoid exertion outdoors." });
    else if (i.feelsLike >= 35)
      tips.push({ id: "heat", level: "caution", title: "Hot", body: "Drink water, avoid hard exercise at midday, and watch for heavy sweating, weakness or dizziness, signs of heat exhaustion." });
    else if (i.feelsLike <= 0)
      tips.push({ id: "cold", level: "caution", title: "Freezing", body: "Dress in layers and cover exposed skin." });
  }

  if (typeof i.precipitation === "number" && i.precipitation > 0)
    tips.push({ id: "rain", level: "info", title: "It’s raining", body: "Carry an umbrella. Roads and paths may be slippery." });

  if (typeof i.windKmh === "number" && i.windKmh >= 40)
    tips.push({ id: "wind", level: "caution", title: "Strong wind", body: "Secure loose items outdoors and take care when cycling or driving." });

  return tips;
}
