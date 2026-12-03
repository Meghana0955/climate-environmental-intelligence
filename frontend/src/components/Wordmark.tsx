import Link from "next/link";

export function Wordmark({ href = "/" }: { href?: string }) {
  return (
    <Link href={href} className="inline-flex items-center gap-2.5">
      <svg viewBox="0 0 24 24" width="24" height="24" fill="none" aria-hidden="true">
        <circle cx="12" cy="12" r="10.5" stroke="var(--accent)" strokeWidth="1.5" />
        <circle cx="12" cy="12" r="6.5" stroke="var(--primary)" strokeWidth="1.5" />
        <circle cx="12" cy="12" r="2.2" fill="var(--primary)" />
      </svg>
      <span className="font-display text-xl font-semibold tracking-tight">Climate Almanac</span>
    </Link>
  );
}
