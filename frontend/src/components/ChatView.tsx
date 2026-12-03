"use client";

import { ArrowUp, Square } from "lucide-react";
import { usePathname } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import { api, streamAnswer } from "@/lib/api";
import type { Chat, Message, Source } from "@/lib/types";
import { useWorkspace } from "@/lib/workspace";
import { Contours } from "./Contours";
import { SourceList } from "./SourceList";

interface Turn {
  key: string;
  role: "user" | "assistant";
  content: string;
  sources: Source[];
  streaming?: boolean;
  error?: string;
}

const SUGGESTIONS = [
  "What causes climate change?",
  "How dangerous is PM2.5?",
  "How do greenhouse gases trap heat?",
  "What can I do to live more sustainably?",
];

const routeChatId = (pathname: string): number | null => {
  const m = /^\/chat\/(\d+)/.exec(pathname);
  return m ? Number(m[1]) : null;
};

export function ChatView() {
  const pathname = usePathname();
  const routeId = routeChatId(pathname);
  const { refreshChats, saved, selected } = useWorkspace();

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
      { key: crypto.randomUUID(), role: "assistant", content: "", sources: [], streaming: true },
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

  const empty = turns.length === 0 && !loadError;

  return (
    <div className="mx-auto flex h-full max-w-3xl flex-col px-4 sm:px-6">
      <div className="flex-1 py-8">
        {loadError && <p role="alert" className="text-danger">{loadError}</p>}

        {empty && (
          <div className="relative pt-6 sm:pt-14">
            <Contours className="pointer-events-none absolute -right-10 -top-4 w-72 opacity-30 sm:w-96 sm:opacity-60" />
            <h1 className="relative max-w-xl text-[2.25rem]">What would you like to understand?</h1>
            <p className="relative mt-3 max-w-lg text-muted">
              Questions are answered from the library of climate and air-quality notes. Choose a place below to add today’s readings.
            </p>
            <ul className="relative mt-8 flex max-w-xl flex-col">
              {SUGGESTIONS.map((s) => (
                <li key={s} className="border-t border-line last:border-b">
                  <button type="button" onClick={() => void send(s)}
                    className="w-full py-3 text-left font-display text-lg hover:text-primary">
                    {s}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}

        <ol className="flex flex-col gap-8" aria-live="polite">
          {turns.map((t) =>
            t.role === "user" ? (
              <li key={t.key} className="self-end max-w-[85%] rounded-2xl rounded-br-sm bg-sand px-4 py-2.5">
                {t.content}
              </li>
            ) : (
              <li key={t.key} className="border-l-2 border-primary/40 pl-4 sm:pl-5">
                {t.content ? (
                  <div className={`prose-answer ${t.streaming ? "streaming-caret" : ""}`}>
                    <ReactMarkdown>{t.content}</ReactMarkdown>
                  </div>
                ) : t.streaming ? (
                  <p className="streaming-caret text-muted">Searching the library</p>
                ) : null}
                {t.error && <p role="alert" className="mt-2 text-danger">{t.error}</p>}
                {!t.streaming && <SourceList sources={t.sources} />}
              </li>
            ),
          )}
        </ol>
        <div ref={bottomRef} />
      </div>

      <form
        onSubmit={(e) => { e.preventDefault(); void send(input); }}
        className="sticky bottom-0 -mx-4 border-t border-line bg-bg px-4 pb-4 pt-3 sm:-mx-6 sm:px-6"
      >
        <div className="flex items-end gap-2 rounded-xl border border-line bg-surface p-2 focus-within:border-primary">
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
              className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-ink text-bg">
              <Square size={16} aria-hidden />
            </button>
          ) : (
            <button type="submit" aria-label="Send question" disabled={input.trim().length < 2}
              className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-primary text-on-primary hover:bg-primary-hover disabled:opacity-40">
              <ArrowUp size={18} aria-hidden />
            </button>
          )}
        </div>
        <div className="mt-2 flex items-center gap-2 text-sm text-muted">
          <label htmlFor="live">Live readings:</label>
          <select id="live" value={liveKey} onChange={(e) => setLiveOverride(e.target.value)}
            className="max-w-[60%] rounded-md border border-line bg-surface px-2 py-1 text-ink">
            <option value="">None</option>
            {places.map((p) => (
              <option key={placeKey(p)} value={placeKey(p)}>{p.name}{p.country ? `, ${p.country}` : ""}</option>
            ))}
          </select>
        </div>
      </form>
    </div>
  );
}
