import Link from "next/link";
import { Wordmark } from "@/components/Wordmark";

const links = [["How it works", "#how"], ["Live data", "#live"], ["Evidence", "#evidence"], ["Security", "#security"]];

export function Nav() {
  return (
    <header className="sticky top-0 z-30 border-b border-line/60 bg-bg/70 backdrop-blur-xl">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-3.5 sm:px-8">
        <Wordmark />
        <nav aria-label="Sections" className="hidden items-center gap-7 text-[0.9375rem] text-muted md:flex">
          {links.map(([label, href]) => <a key={href} href={href} className="hover:text-ink">{label}</a>)}
        </nav>
        <div className="flex items-center gap-3 text-[0.9375rem]">
          <Link href="/login" className="text-muted hover:text-ink">Sign in</Link>
          <Link href="/register" className="btn btn-primary px-4 py-2">Get started</Link>
        </div>
      </div>
    </header>
  );
}
