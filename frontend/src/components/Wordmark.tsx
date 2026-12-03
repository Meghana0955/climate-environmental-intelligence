import Link from "next/link";

export function Wordmark({ href = "/" }: { href?: string }) {
  return (
    <Link href={href} className="inline-flex items-baseline gap-2">
      <span className="font-display text-xl font-semibold tracking-tight">Climate Almanac</span>
    </Link>
  );
}
