"use client";

import { BookOpen, Cloud, MapPin, MessageSquare, Plus, Trash2, X } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { useWorkspace } from "@/lib/workspace";
import { LocationChip } from "./LocationChip";
import { Wordmark } from "./Wordmark";

const navLink = "flex items-center gap-2.5 rounded-md px-3 py-2 text-[0.9375rem] hover:bg-sand/60";

export function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, logout } = useAuth();
  const { chats, deleteChat, saved, removePlace, select } = useWorkspace();
  const activeChat = /^\/chat\/(\d+)/.exec(pathname)?.[1];

  async function signOut() {
    await logout();
    router.replace("/");
  }

  return (
    <div className="flex h-full flex-col gap-5 overflow-y-auto px-4 py-5">
      <Wordmark href="/chat" />
      <LocationChip onNavigate={onNavigate} />

      <nav className="flex flex-col gap-1" aria-label="Main">
        <Link href="/chat" onClick={onNavigate} aria-current={pathname === "/chat" ? "page" : undefined}
          className={`${navLink} ${pathname === "/chat" ? "bg-sand/70 font-medium" : ""}`}>
          <Plus size={17} aria-hidden /> New chat
        </Link>
        <Link href="/dashboard" onClick={onNavigate} aria-current={pathname === "/dashboard" ? "page" : undefined}
          className={`${navLink} ${pathname === "/dashboard" ? "bg-sand/70 font-medium" : ""}`}>
          <Cloud size={17} aria-hidden /> Live conditions
        </Link>
        {user?.role === "admin" && (
          <Link href="/admin" onClick={onNavigate} aria-current={pathname === "/admin" ? "page" : undefined}
            className={`${navLink} ${pathname === "/admin" ? "bg-sand/70 font-medium" : ""}`}>
            <BookOpen size={17} aria-hidden /> Library
          </Link>
        )}
      </nav>

      <section aria-labelledby="chats-h" className="min-h-0">
        <h2 id="chats-h" className="mb-1.5 px-3 font-sans text-[0.8125rem] font-medium uppercase tracking-[0.12em] text-muted">
          Conversations
        </h2>
        {chats.length === 0 ? (
          <p className="px-3 text-sm text-muted">Nothing yet. Ask your first question.</p>
        ) : (
          <ul className="flex flex-col">
            {chats.map((c) => (
              <li key={c.id} className="group relative">
                <Link href={`/chat/${c.id}`} onClick={onNavigate}
                  aria-current={String(c.id) === activeChat ? "page" : undefined}
                  className={`${navLink} pr-9 ${String(c.id) === activeChat ? "bg-sand/70 font-medium" : ""}`}>
                  <MessageSquare size={15} aria-hidden className="shrink-0 text-muted" />
                  <span className="truncate">{c.title}</span>
                </Link>
                <button type="button" aria-label={`Delete conversation: ${c.title}`}
                  onClick={async () => { await deleteChat(c.id); if (String(c.id) === activeChat) router.replace("/chat"); }}
                  className="absolute right-1.5 top-1/2 flex size-8 -translate-y-1/2 items-center justify-center rounded-md text-muted opacity-0 hover:text-danger focus-visible:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-100">
                  <Trash2 size={15} aria-hidden />
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="places-h">
        <h2 id="places-h" className="mb-1.5 px-3 font-sans text-[0.8125rem] font-medium uppercase tracking-[0.12em] text-muted">
          Saved places
        </h2>
        {saved.length === 0 ? (
          <p className="px-3 text-sm text-muted">Search a city under Live conditions and save it.</p>
        ) : (
          <ul>
            {saved.map((p) => (
              <li key={p.id} className="group relative">
                <Link href="/dashboard" onClick={() => { select(p); onNavigate?.(); }} className={`${navLink} pr-9`}>
                  <MapPin size={15} aria-hidden className="shrink-0 text-muted" />
                  <span className="truncate">{p.name}{p.country ? `, ${p.country}` : ""}</span>
                </Link>
                <button type="button" aria-label={`Remove ${p.name} from saved places`} onClick={() => void removePlace(p.id)}
                  className="absolute right-1.5 top-1/2 flex size-8 -translate-y-1/2 items-center justify-center rounded-md text-muted opacity-0 hover:text-danger focus-visible:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-100">
                  <X size={15} aria-hidden />
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      <div className="mt-auto border-t border-line pt-4 text-sm">
        <p className="truncate font-medium">{user?.name}</p>
        <p className="truncate text-muted">{user?.email}</p>
        <button type="button" onClick={signOut} className="mt-2 text-primary underline underline-offset-2">
          Sign out
        </button>
      </div>
    </div>
  );
}
