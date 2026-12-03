"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api } from "./api";
import type { Chat, GeoResult, SavedLocation } from "./types";

/** A place the user is currently looking at: saved or just searched. */
export interface Place { name: string; country: string; latitude: number; longitude: number }

interface Workspace {
  chats: Chat[];
  refreshChats: () => Promise<void>;
  deleteChat: (id: number) => Promise<void>;
  saved: SavedLocation[];
  savePlace: (p: Place) => Promise<void>;
  removePlace: (id: number) => Promise<void>;
  selected: Place | null;
  select: (p: Place | null) => void;
}

const Ctx = createContext<Workspace | null>(null);
const SELECTED_KEY = "climate.selectedPlace";

export const placeFromGeo = (g: GeoResult): Place => ({
  name: g.name, country: g.country, latitude: g.latitude, longitude: g.longitude,
});

export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const [chats, setChats] = useState<Chat[]>([]);
  const [saved, setSaved] = useState<SavedLocation[]>([]);
  const [selected, setSelected] = useState<Place | null>(null);

  const refreshChats = useCallback(async () => setChats(await api<Chat[]>("/api/chats")), []);

  useEffect(() => {
    void refreshChats().catch(() => {});
    api<SavedLocation[]>("/api/locations").then(setSaved).catch(() => {});
    try {
      const raw = localStorage.getItem(SELECTED_KEY);
      if (raw) setSelected(JSON.parse(raw));
    } catch { /* storage unavailable: start with no selection */ }
  }, [refreshChats]);

  const select = useCallback((p: Place | null) => {
    setSelected(p);
    try {
      if (p) localStorage.setItem(SELECTED_KEY, JSON.stringify(p));
      else localStorage.removeItem(SELECTED_KEY);
    } catch { /* ignore */ }
  }, []);

  const deleteChat = useCallback(async (id: number) => {
    await api(`/api/chats/${id}`, { method: "DELETE" });
    setChats((c) => c.filter((x) => x.id !== id));
  }, []);

  const savePlace = useCallback(async (p: Place) => {
    const created = await api<SavedLocation>("/api/locations", { method: "POST", json: p });
    setSaved((s) => [...s, created]);
  }, []);

  const removePlace = useCallback(async (id: number) => {
    await api(`/api/locations/${id}`, { method: "DELETE" });
    setSaved((s) => s.filter((x) => x.id !== id));
  }, []);

  const value = useMemo(
    () => ({ chats, refreshChats, deleteChat, saved, savePlace, removePlace, selected, select }),
    [chats, refreshChats, deleteChat, saved, savePlace, removePlace, selected, select],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useWorkspace(): Workspace {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useWorkspace must be used inside <WorkspaceProvider>");
  return ctx;
}
