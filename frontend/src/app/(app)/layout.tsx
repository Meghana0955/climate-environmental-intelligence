"use client";

import { Menu } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Sidebar } from "@/components/Sidebar";
import { useAuth } from "@/lib/auth";
import { WorkspaceProvider } from "@/lib/workspace";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [loading, user, router]);

  if (loading || !user) {
    return <div className="grid min-h-dvh place-items-center text-muted" role="status">Loading your workspace…</div>;
  }

  return (
    <WorkspaceProvider>
      <div className="flex h-dvh">
        <aside className="hidden w-72 shrink-0 border-r border-line bg-surface md:block">
          <Sidebar />
        </aside>

        {open && (
          <div className="fixed inset-0 z-40 md:hidden">
            <button aria-label="Close menu" className="absolute inset-0 bg-ink/40" onClick={() => setOpen(false)} />
            <aside className="absolute inset-y-0 left-0 w-[19rem] max-w-[85vw] bg-surface shadow-xl">
              <Sidebar onNavigate={() => setOpen(false)} />
            </aside>
          </div>
        )}

        <div className="flex min-w-0 flex-1 flex-col">
          <header className="flex items-center gap-3 border-b border-line px-4 py-3 md:hidden">
            <button aria-label="Open menu" onClick={() => setOpen(true)} className="flex size-10 items-center justify-center rounded-md hover:bg-tint/60">
              <Menu size={20} aria-hidden />
            </button>
            <span className="font-display text-lg font-semibold">Climate Almanac</span>
          </header>
          <main className="min-h-0 flex-1 overflow-y-auto">{children}</main>
        </div>
      </div>
    </WorkspaceProvider>
  );
}
