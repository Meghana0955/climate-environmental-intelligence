"use client";

import { ArrowUp, Check, Copy, MapPin, Sparkles, Square } from "lucide-react";
import { usePathname, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, streamAnswer } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Chat, Message, Source } from "@/lib/types";
import { useWorkspace } from "@/lib/workspace";
import { AnimatedMarkdown } from "./AnimatedMarkdown";
import { Aurora } from "./Aurora";
import { Contours } from "./Contours";
import { SourceList } from "./SourceList";

interface Turn {
  key: string;
  role: "user" | "assistant";
  content: string;
  sources: Source[];
  streaming?: boolean;
  fresh?: boolean; // streamed in this session: animate words (history loads are static)
  error?: string;
}

const SUGGESTIONS = [
  "What causes climate change?",
  "How dangerous is PM2.5?",
  "How do greenhouse gases trap heat?",
  "What can I do to live more sustainably?",
];

const firstName = (full?: string) => (full ?? "").trim().split(/\s+/)[0] || "there";

function CopyButton({ text }: { text: string }) {
  const [done, setDone] = useState(false);
  return (
    <button type="button" aria-label={done ? "Copied" : "Copy answer"}
      onClick={async () => {
        try { await navigator.clipboard.writeText(text); setDone(true); setTimeout(() => setDone(false), 1600); } catch { /* clipboard blocked */ }
      }}
      className="flex items-center gap-1.5 rounded-md px-2 py-1 text-xs text-muted hover:text-ink">
      {done ? <Check size={13} aria-hidden /> : <Copy size={13} aria-hidden />} {done ? "Copied" : "Copy"}
    </button>
  );
}

const routeChatId = (pathname: string): number | null => {
  const m = /^\/chat\/(\d+)/.exec(pathname);
  return m ? Number(m[1]) : null;
};

export function ChatView() {
  const pathname = usePathname();
  const routeId = routeChatId(pathname);
  const { refreshChats, saved, active: selected } = useWorkspace();
  const { user } = useAuth();
  const prefill = useSearchParams().get("q");

  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [liveOverride, setLiveOverride] = useState<string | null>(null);
  const [trackedRoute, setTrackedRoute] = useState<number | null>(routeId);
  const [ownedChat, setOwnedChat] = useState<number | null>(null);
  const abortRef = useRef<{ controller: AbortController; chatId: number } | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  const placeKey = (p: { latitude: number; longitude: number }) => `${p.latitude},${p.longitude}`;
  const places = [...saved, ...(selected && !saved.some((s) => placeKey(s) === placeKey(selected)) ? [selected] : [])];

  // Defaults to the place picked on the dashboard until the user chooses otherwise.
  const liveKey = liveOverride ?? (selected ? placeKey(selected) : "");

  // Switching to a different conversation clears the view during render (React's
  // recommended pattern) unless it is the chat this view just created itself.
  if (routeId !== trackedRoute) {
    setTrackedRoute(routeId);
    if (routeId !== ownedChat) {
      setOwnedChat(null);
      setTurns([]);
      setLoadError(null);
    }
  }

  // Cancel a stream that belongs to a conversation we have navigated away from.
  useEffect(() => {
    const running = abortRef.current;
    if (running && running.chatId !== routeId) running.controller.abort();
  }, [routeId]);

  // Load history for an existing conversation.
  useEffect(() => {
    if (routeId === null || ownedChat === routeId) return;
    let cancelled = false;
    api<Message[]>(`/api/chats/${routeId}/messages`)
      .then((ms) => {
        if (!cancelled)
          setTurns(ms.map((m) => ({ key: `m${m.id}`, role: m.role, content: m.content, sources: m.sources ?? [] })));
      })
      .catch(() => { if (!cancelled) setLoadError("This conversation could not be loaded."); });
    return () => { cancelled = true; };
  }, [routeId, ownedChat]);

  useEffect(() => { bottomRef.current?.scrollIntoView({ block: "end" }); }, [turns]);
  useEffect(() => () => abortRef.current?.controller.abort(), []);

  const patchLast = (fn: (t: Turn) => Turn) =>
    setTurns((ts) => ts.map((t, i) => (i === ts.length - 1 && t.role === "assistant" ? fn(t) : t)));

  const send = useCallback(async (text: string) => {
    const question = text.trim();
    if (question.length < 2 || busy) return;
    setInput("");
    setBusy(true);

    let chatId = routeId;
    try {
      if (chatId === null) {
        const chat = await api<Chat>("/api/chats", { method: "POST", json: {} });
        chatId = chat.id;
        setOwnedChat(chat.id); // tells the route-change logic not to wipe or reload this chat
        window.history.replaceState(null, "", `/chat/${chat.id}`);
      }
    } catch {
      setBusy(false);
      setTurns((t) => [...t, { key: crypto.randomUUID(), role: "assistant", content: "", sources: [], error: "Could not start a conversation. Please try again." }]);
      return;
    }

    setTurns((t) => [
      ...t,
      { key: crypto.randomUUID(), role: "user", content: question, sources: [] },
      { key: crypto.randomUUID(), role: "assistant", content: "", sources: [], streaming: true, fresh: true },
    ]);

    const place = places.find((p) => placeKey(p) === liveKey);
    const controller = new AbortController();
    abortRef.current = { controller, chatId };
    try {
      await streamAnswer(
        chatId,
        question,
        place ? { name: place.name, latitude: place.latitude, longitude: place.longitude } : null,
        {
          onSources: (sources) => patchLast((t) => ({ ...t, sources })),
          onToken: (tok) => patchLast((t) => ({ ...t, content: t.content + tok })),
          onError: (message) => patchLast((t) => ({ ...t, error: message })),
          onDone: () => {},
        },
        controller.signal,
      );
    } catch (e) {
      if ((e as Error).name !== "AbortError") patchLast((t) => ({ ...t, error: "The connection was interrupted." }));
    } finally {
      patchLast((t) => ({ ...t, streaming: false }));
      setBusy(false);
      void refreshChats();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [busy, routeId, liveKey, saved, selected, refreshChats]);

  // A question handed over from another page (?q=...) is sent once, then removed from the URL.
  const prefilled = useRef(false);
  useEffect(() => {
    if (!prefill || prefilled.current) return;
    const id = setTimeout(() => {
      if (prefilled.current) return;
      prefilled.current = true;
      window.history.replaceState(null, "", pathname);
      void send(prefill);
    }, 0);
    return () => clearTimeout(id);
  }, [prefill, pathname, send]);

  const empty = turns.length === 0 && !loadError;
  const hour = new Date().getHours();
  const greeting = hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";
  const contextual = selected
    ? [`Is the air safe to breathe in ${selected.name} today?`, `What does today’s weather in ${selected.name} mean for my health?`]
    : [];

  return (
    <div className="relative isolate h-full">
      {empty && <Aurora />}
      <div className="mx-auto flex h-full max-w-3xl flex-col px-4 sm:px-6">
        <div className="flex-1 py-8">
          {loadError && <p role="alert" className="text-danger">{loadError}</p>}

          {empty && (
            <div className="relative pt-4 sm:pt-12">
              <Contours className="contours-spin pointer-events-none absolute -right-16 -top-10 -z-10 w-80 opacity-30 sm:w-[26rem] sm:opacity-50" />
              <p className="rise flex items-center gap-2 text-sm font-medium uppercase tracking-[0.14em] text-accent-text">
                <Sparkles size={14} aria-hidden /> {greeting}, {firstName(user?.name)}
              </p>
              <h1 className="rise mt-3 max-w-xl text-[2.5rem] leading-[1.08] sm:text-[3rem]" style={{ ["--d" as string]: "80ms" }}>
                What would you like to <em className="gradient-text">understand</em>?
              </h1>
              <p className="rise mt-4 max-w-lg text-muted" style={{ ["--d" as string]: "160ms" }}>
                Answers come from a library of climate and air-quality notes, with the passages shown.
                {selected ? ` Live readings for ${selected.name} will be included.` : " Pick a place below to add today’s readings."}
              </p>
              <ul className="mt-9 grid gap-3 sm:grid-cols-2">
                {[...contextual.map((q) => ({ q, live: true })), ...SUGGESTIONS.map((q) => ({ q, live: false }))].slice(0, 6).map((item, i) => (
                  <li key={item.q} className="rise" style={{ ["--d" as string]: `${240 + i * 70}ms` }}>
                    <button type="button" onClick={() => void send(item.q)}
                      className="glass group h-full w-full !rounded-2xl p-4 text-left transition hover:-translate-y-0.5 hover:border-primary">
                      {item.live && <span className="mb-1.5 flex items-center gap-1.5 text-xs font-medium text-primary"><MapPin size={12} aria-hidden /> Uses live readings</span>}
                      <span className="font-display text-[1.05rem] leading-snug group-hover:text-primary">{item.q}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <ol className="flex flex-col gap-8" aria-live="polite">
            {turns.map((t) =>
              t.role === "user" ? (
                <li key={t.key} className="rise max-w-[85%] self-end rounded-2xl rounded-br-sm bg-sand px-4 py-2.5">
                  {t.content}
                </li>
              ) : (
                <li key={t.key} className="rise border-l-2 border-primary/40 pl-4 sm:pl-5">
                  {t.content ? (
                    <div className={`prose-answer ${t.streaming ? "streaming-caret" : ""}`}>
                      <AnimatedMarkdown content={t.content} animate={!!t.fresh} />
                    </div>
                  ) : t.streaming ? (
                    <div className="space-y-2.5 py-1" role="status" aria-label="Searching the library">
                      <p className="text-sm text-muted">Searching the library…</p>
                      <div className="shimmer h-3 w-11/12 rounded" /><div className="shimmer h-3 w-3/4 rounded" /><div className="shimmer h-3 w-2/3 rounded" />
                    </div>
                  ) : null}
                  {t.error && <p role="alert" className="mt-2 text-danger">{t.error}</p>}
                  {!t.streaming && t.content && (
                    <div className="mt-2 flex items-center"><CopyButton text={t.content} /></div>
                  )}
                  {!t.streaming && <SourceList sources={t.sources} />}
                </li>
              ),
            )}
          </ol>
          <div ref={bottomRef} />
        </div>

        <form
          onSubmit={(e) => { e.preventDefault(); void send(input); }}
          className="sticky bottom-0 -mx-4 bg-gradient-to-t from-bg via-bg/95 to-transparent px-4 pb-4 pt-6 sm:-mx-6 sm:px-6"
        >
          <div className="glass flex items-end gap-2 !rounded-2xl p-2 focus-within:border-primary">
            <label htmlFor="q" className="sr-only">Your question</label>
            <textarea
              id="q" rows={1} value={input} maxLength={2000}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void send(input); } }}
              placeholder="Ask about climate or air quality…"
              className="max-h-40 min-h-10 flex-1 resize-none bg-transparent px-2 py-2 outline-none placeholder:text-muted/70"
            />
            {busy ? (
              <button type="button" aria-label="Stop generating" onClick={() => abortRef.current?.controller.abort()}
                className="btn flex size-10 shrink-0 !p-0 bg-ink text-bg">
                <Square size={15} aria-hidden />
              </button>
            ) : (
              <button type="submit" aria-label="Send question" disabled={input.trim().length < 2} className="btn btn-primary size-10 shrink-0 !p-0">
                <ArrowUp size={18} aria-hidden />
              </button>
            )}
          </div>
          <div className="mt-2 flex items-center gap-2 text-sm text-muted">
            <MapPin size={14} aria-hidden />
            <label htmlFor="live">Live readings:</label>
            <select id="live" value={liveKey} onChange={(e) => setLiveOverride(e.target.value)}
              className="max-w-[60%] rounded-md border border-line bg-surface/80 px-2 py-1 text-ink">
              <option value="">None</option>
              {places.map((p) => (
                <option key={placeKey(p)} value={placeKey(p)}>{p.name}{p.country ? `, ${p.country}` : ""}</option>
              ))}
            </select>
          </div>
        </form>
      </div>
    </div>
  );
}
