import Link from "next/link";
import { Contours } from "@/components/Contours";
import { Wordmark } from "@/components/Wordmark";

const steps = [
  ["Ask", "Put a plain question to the reading list: why the planet is warming, what PM2.5 does to lungs, what actually helps."],
  ["Check the source", "Every answer lists the passages it was built from, with how closely each one matched your question."],
  ["Add a place", "Pick a city and today's temperature, wind and air quality are woven in, clearly marked as live readings."],
];

export default function Landing() {
  return (
    <div className="mx-auto flex min-h-dvh max-w-6xl flex-col px-5 sm:px-8">
      <header className="flex items-center justify-between py-6">
        <Wordmark />
        <nav className="flex items-center gap-5 text-[0.9375rem]">
          <Link href="/login" className="text-muted hover:text-ink">Sign in</Link>
          <Link href="/register" className="rounded-md bg-primary px-4 py-2 font-medium text-on-primary hover:bg-primary-hover">
            Create account
          </Link>
        </nav>
      </header>

      <main className="grid flex-1 items-center gap-10 py-10 lg:grid-cols-[1.1fr_0.9fr] lg:py-16">
        <div>
          <p className="mb-4 text-[0.8125rem] font-medium uppercase tracking-[0.14em] text-accent-text">
            Climate · Air quality · Sustainability
          </p>
          <h1 className="text-[2.25rem] sm:text-[3.25rem]">
            Ask the climate a plain question, and see where the answer came from.
          </h1>
          <p className="mt-6 max-w-xl text-lg text-muted">
            A small, curated library of environmental science, searched by meaning rather than keywords.
            Answers stay inside what the library says, and say so when it does not cover your question.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/register" className="rounded-md bg-primary px-5 py-3 font-medium text-on-primary hover:bg-primary-hover">
              Start asking
            </Link>
            <Link href="/login" className="rounded-md border border-line px-5 py-3 font-medium hover:border-ink">
              I already have an account
            </Link>
          </div>
        </div>
        <Contours className="mx-auto w-full max-w-md lg:max-w-none" />
      </main>

      <section aria-labelledby="how" className="border-t border-line py-12">
        <h2 id="how" className="mb-8 text-[1.625rem]">How it works</h2>
        <ol className="grid gap-8 sm:grid-cols-3">
          {steps.map(([title, body], i) => (
            <li key={title} className="border-l border-line pl-5">
              <span className="num font-display text-3xl text-accent-text">{String(i + 1).padStart(2, "0")}</span>
              <h3 className="mt-2 text-xl">{title}</h3>
              <p className="mt-2 text-muted">{body}</p>
            </li>
          ))}
        </ol>
      </section>

      <footer className="border-t border-line py-6 text-sm text-muted">
        Live weather and air quality from Open-Meteo. Built as a retrieval-augmented generation project.
      </footer>
    </div>
  );
}
