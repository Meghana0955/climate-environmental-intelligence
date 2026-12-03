"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api } from "./api";
import type { Chat, GeoResult, SavedLocation } from "./types";

/** A place the user is currently looking at: saved or just searched. */
export interface Place { name: string; country: string; latitude: number; longitude: number; isCurrent?: boolean }

interface Workspace {
  chats: Chat[];
  refreshChats: () => Promise<void>;
  deleteChat: (id: number) => Promise<void>;
  saved: SavedLocation[];
  savePlace: (p: Place) => Promise<void>;
  removePlace: (id: number) => Promise<void>;
  /** A place the user explicitly chose (search or saved). Null means "use my location". */
  selected: Place | null;
  select: (p: Place | null) => void;
  /** The device's location, named, and cached in this browser only. */
  current: Place | null;
  locating: boolean;
  locateError: string | null;
  locate: () => void;
  /** What the app shows by default: the chosen place, else the current location. */
  active: Place | null;
}

const Ctx = createContext<Workspace | null>(null);
const SELECTED_KEY = "climate.selectedPlace";
const CURRENT_KEY = "climate.currentPlace";

function readPlace(key: string): Place | null {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as Place) : null;
  } catch {
    return null; // storage unavailable or corrupted
  }
}
function writePlace(key: string, p: Place | null) {
  try {
    if (p) localStorage.setItem(key, JSON.stringify(p));
    else localStorage.removeItem(key);
  } catch { /* ignore */ }
}

export const placeFromGeo = (g: GeoResult): Place => ({
  name: g.name, country: g.country, latitude: g.latitude, longitude: g.longitude,
});

export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const [chats, setChats] = useState<Chat[]>([]);
  const [saved, setSaved] = useState<SavedLocation[]>([]);
  // Only rendered after sign-in resolves on the client, so reading storage here is safe.
  const [selected, setSelected] = useState<Place | null>(() => readPlace(SELECTED_KEY));
  const [current, setCurrent] = useState<Place | null>(() => readPlace(CURRENT_KEY));
  const [locating, setLocating] = useState(false);
  const [locateError, setLocateError] = useState<string | null>(null);

  const refreshChats = useCallback(async () => setChats(await api<Chat[]>("/api/chats")), []);

  useEffect(() => {
    api<Chat[]>("/api/chats").then(setChats).catch(() => {});
    api<SavedLocation[]>("/api/locations").then(setSaved).catch(() => {});
  }, []);

  const select = useCallback((p: Place | null) => {
    setSelected(p);
    writePlace(SELECTED_KEY, p);
  }, []);

  const locate = useCallback(() => {
    if (typeof navigator === "undefined" || !("geolocation" in navigator)) {
      setLocateError("This browser can't share a location. Search for a city instead.");
      return;
    }
    setLocating(true);
    setLocateError(null);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const { latitude, longitude } = pos.coords;
        try {
          const geo = await api<GeoResult>(`/api/geocode/reverse?lat=${latitude}&lon=${longitude}`);
          const place = { ...placeFromGeo(geo), isCurrent: true };
          setCurrent(place);
          writePlace(CURRENT_KEY, place);
        } catch {
          setLocateError("Found you, but couldn't look up the place name.");
        } finally {
          setLocating(false);
        }
      },
      (err) => {
        setLocating(false);
        setLocateError(
          err.code === 1
            ? "Location is blocked for this site. Allow it in your browser's site settings, or search for a city."
            : "Couldn't get your location. Search for a city instead.",
        );
      },
      { enableHighAccuracy: false, timeout: 10000, maximumAge: 10 * 60 * 1000 },
    );
  }, []);

  const deleteChat = useCallback(async (id: number) => {
    await api(`/api/chats/${id}`, { method: "DELETE" });
    setChats((c) => c.filter((x) => x.id !== id));
  }, []);

  const savePlace = useCallback(async (p: Place) => {
    const { name, country, latitude, longitude } = p;
    const created = await api<SavedLocation>("/api/locations", { method: "POST", json: { name, country, latitude, longitude } });
    setSaved((s) => [...s, created]);
  }, []);

  const removePlace = useCallback(async (id: number) => {
    await api(`/api/locations/${id}`, { method: "DELETE" });
    setSaved((s) => s.filter((x) => x.id !== id));
  }, []);

  const active = selected ?? current;
  const value = useMemo(
    () => ({ chats, refreshChats, deleteChat, saved, savePlace, removePlace, selected, select, current, locating, locateError, locate, active }),
    [chats, refreshChats, deleteChat, saved, savePlace, removePlace, selected, select, current, locating, locateError, locate, active],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useWorkspace(): Workspace {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useWorkspace must be used inside <WorkspaceProvider>");
  return ctx;
}
