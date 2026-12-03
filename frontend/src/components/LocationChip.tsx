"use client";

import { Loader2, Locate } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { CurrentWeather } from "@/lib/types";
import { useWorkspace } from "@/lib/workspace";

/** Glanceable conditions for the active place, or a prompt to share the location. */
export function LocationChip({ onNavigate }: { onNavigate?: () => void }) {
  const { active, locate, locating } = useWorkspace();
  const [reading, setReading] = useState<{ key: string; w: CurrentWeather } | null>(null);
  const key = active ? `${active.latitude},${active.longitude}` : null;

  useEffect(() => {
    if (!active || key === null) return;
    let cancelled = false;
    api<CurrentWeather>(`/api/weather/current?lat=${active.latitude}&lon=${active.longitude}`)
      .then((w) => { if (!cancelled) setReading({ key, w }); })
      .catch(() => {});
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  if (!active) {
    return (
      <button type="button" onClick={locate} disabled={locating}
        className="glass flex w-full items-center gap-2.5 !rounded-xl px-3.5 py-3 text-left text-sm transition hover:border-primary">
        {locating ? <Loader2 size={16} className="animate-spin text-primary" aria-hidden /> : <Locate size={16} className="text-primary" aria-hidden />}
        <span>{locating ? "Finding you…" : "Show weather for my location"}</span>
      </button>
    );
  }

  const w = reading?.key === key ? reading.w : null;
  return (
    <Link href="/dashboard" onClick={onNavigate} className="glass block !rounded-xl px-3.5 py-3 transition hover:border-primary"
      aria-label={`Conditions in ${active.name}${w ? `: ${Math.round(w.temperature_2m)} degrees, ${w.weather_description}` : ""}`}>
      <span className="flex items-center gap-1.5 truncate text-xs text-muted">
        {active.isCurrent && <Locate size={12} aria-hidden className="shrink-0 text-primary" />}
        <span className="truncate">{active.name}</span>
      </span>
      {w ? (
        <span className="mt-0.5 flex items-baseline gap-2">
          <span className="num font-display text-[1.65rem] leading-none">{Math.round(w.temperature_2m)}°</span>
          <span className="truncate text-sm text-muted">{w.weather_description}</span>
        </span>
      ) : (
        <span className="shimmer mt-1.5 block h-6 w-24 rounded" aria-hidden="true" />
      )}
    </Link>
  );
}
