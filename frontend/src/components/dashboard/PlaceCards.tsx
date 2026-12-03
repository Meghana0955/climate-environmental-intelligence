"use client";

import { MapPin } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { CurrentAirQuality, CurrentWeather, SavedLocation } from "@/lib/types";
import type { Place } from "@/lib/workspace";

interface Snapshot { temp: number; desc: string; pm25: string | null }

/** Compact live card for a saved place. Fetches its own readings. */
function PlaceCard({ place, active, onPick }: { place: SavedLocation; active: boolean; onPick: () => void }) {
  const [snap, setSnap] = useState<Snapshot | null | "error">(null);

  useEffect(() => {
    let cancelled = false;
    const q = `lat=${place.latitude}&lon=${place.longitude}`;
    Promise.allSettled([api<CurrentWeather>(`/api/weather/current?${q}`), api<CurrentAirQuality>(`/api/air-quality/current?${q}`)]).then(([w, a]) => {
      if (cancelled) return;
      if (w.status !== "fulfilled") return setSnap("error");
      setSnap({
        temp: w.value.temperature_2m,
        desc: w.value.weather_description,
        pm25: a.status === "fulfilled" ? a.value.pm2_5_status : null,
      });
    });
    return () => { cancelled = true; };
  }, [place.latitude, place.longitude]);

  return (
    <li>
      <button type="button" onClick={onPick} aria-pressed={active}
        className={`glass w-full !rounded-2xl p-4 text-left transition hover:-translate-y-0.5 ${active ? "!border-primary" : ""}`}>
        <p className="flex items-center gap-1.5 text-sm font-medium"><MapPin size={14} className="text-primary" aria-hidden /> <span className="truncate">{place.name}</span></p>
        {snap === null ? (
          <div className="mt-3 space-y-2" aria-label="Loading"><div className="shimmer h-7 w-16 rounded" /><div className="shimmer h-3 w-24 rounded" /></div>
        ) : snap === "error" ? (
          <p className="mt-3 text-sm text-muted">Unavailable</p>
        ) : (
          <>
            <p className="num mt-2 font-display text-3xl">{Math.round(snap.temp)}°</p>
            <p className="truncate text-sm text-muted">{snap.desc}</p>
            {snap.pm25 && <p className="mt-1.5 truncate text-xs text-muted">Air: <span className="font-medium text-ink">{snap.pm25}</span></p>}
          </>
        )}
      </button>
    </li>
  );
}

export function PlaceCards({ places, active, onPick }: { places: SavedLocation[]; active: Place | null; onPick: (p: SavedLocation) => void }) {
  if (places.length === 0) return null;
  return (
    <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
      {places.slice(0, 8).map((p) => (
        <PlaceCard key={p.id} place={p} active={!!active && active.latitude === p.latitude && active.longitude === p.longitude} onPick={() => onPick(p)} />
      ))}
    </ul>
  );
}
