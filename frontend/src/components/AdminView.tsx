"use client";

import { Trash2, Upload } from "lucide-react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface Doc { id: number; source: string; title: string; category: string; chunks: number }

export function AdminView() {
  const { user } = useAuth();
  const router = useRouter();
  const [docs, setDocs] = useState<Doc[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const [category, setCategory] = useState("");
  const isAdmin = user?.role === "admin";

  useEffect(() => {
    if (user && !isAdmin) router.replace("/chat");
  }, [user, isAdmin, router]);

  const load = useCallback(() => api<Doc[]>("/api/admin/documents").then(setDocs).catch((e: Error) => setError(e.message)), []);
  useEffect(() => { if (isAdmin) void load(); }, [isAdmin, load]);

  async function upload(e: React.FormEvent) {
    e.preventDefault();
    const file = fileRef.current?.files?.[0];
    if (!file) { setError("Choose a .txt or .md file first."); return; }
    setBusy(true); setError(null); setNotice(null);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("category", category);
      const doc = await api<Doc>("/api/admin/documents", { method: "POST", body: form });
      setNotice(`“${doc.title}” added as ${doc.chunks} searchable passages.`);
      if (fileRef.current) fileRef.current.value = "";
      setCategory("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setBusy(false);
    }
  }

  async function remove(d: Doc) {
    if (!window.confirm(`Remove “${d.title}” from the library? Its passages will no longer be searchable.`)) return;
    setError(null); setNotice(null);
    try {
      await api(`/api/admin/documents/${d.id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not remove the document.");
    }
  }

  if (!isAdmin) return null;

  return (
    <div className="mx-auto max-w-3xl px-4 py-8 sm:px-8">
      <h1 className="text-[2.25rem]">The library</h1>
      <p className="mt-2 text-muted">Documents the assistant answers from. Uploads are split into passages and searchable straight away.</p>

      <form onSubmit={upload} className="mt-8 flex flex-col gap-4 border-y border-line py-6 sm:flex-row sm:items-end">
        <label className="flex-1 text-sm font-medium">
          File (.txt or .md, up to 200 KB)
          <input ref={fileRef} type="file" accept=".txt,.md,text/plain,text/markdown"
            className="mt-1.5 block w-full rounded-md border border-line bg-surface px-3 py-2 text-sm file:mr-3 file:rounded file:border-0 file:bg-sand file:px-3 file:py-1 file:text-ink" />
        </label>
        <label className="text-sm font-medium sm:w-48">
          Category (optional)
          <input value={category} onChange={(e) => setCategory(e.target.value)} maxLength={120}
            className="mt-1.5 w-full rounded-md border border-line bg-surface px-3 py-2 focus:border-primary" />
        </label>
        <button type="submit" disabled={busy}
          className="flex items-center justify-center gap-2 rounded-md bg-primary px-4 py-2.5 font-medium text-on-primary hover:bg-primary-hover disabled:opacity-60">
          <Upload size={16} aria-hidden /> {busy ? "Adding…" : "Add to library"}
        </button>
      </form>
      <p role="alert" className="mt-3 min-h-6 text-sm text-danger">{error}</p>
      {notice && <p role="status" className="text-sm text-primary">{notice}</p>}

      <h2 className="mb-2 mt-8 text-[1.625rem]">Documents {docs && <span className="num text-base text-muted">({docs.length})</span>}</h2>
      {docs === null ? (
        <p className="text-muted" role="status">Loading…</p>
      ) : (
        <ul className="divide-y divide-line border-y border-line">
          {docs.map((d) => (
            <li key={d.id} className="flex items-center justify-between gap-4 py-3">
              <div className="min-w-0">
                <p className="truncate font-medium">{d.title}</p>
                <p className="truncate text-sm text-muted">{d.category} · {d.source} · <span className="num">{d.chunks}</span> passages</p>
              </div>
              <button type="button" onClick={() => void remove(d)} aria-label={`Remove ${d.title}`}
                className="flex size-9 shrink-0 items-center justify-center rounded-md text-muted hover:text-danger">
                <Trash2 size={16} aria-hidden />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
