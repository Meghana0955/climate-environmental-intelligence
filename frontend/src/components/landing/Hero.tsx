import Link from "next/link";
import { Contours } from "@/components/Contours";
import { Aurora } from "@/components/Aurora";
import { Reveal, TextReveal } from "@/components/motion";
import { HeroDemo } from "./HeroDemo";

export function Hero() {
  return (
    <section className="relative isolate overflow-hidden">
      <Aurora />
      <Contours className="contours-spin pointer-events-none absolute -right-24 -top-10 -z-10 w-[28rem] opacity-30 sm:w-[40rem] sm:opacity-60" />
      <div className="mx-auto grid max-w-6xl items-center gap-12 px-5 pb-20 pt-14 sm:px-8 lg:grid-cols-[1.05fr_0.95fr] lg:pt-24">
        <div>
          <Reveal>
            <p className="mb-5 inline-flex items-center gap-2 rounded-full border border-line bg-surface/60 px-3.5 py-1.5 text-[0.8125rem] font-medium text-accent-text backdrop-blur">
              <span className="size-1.5 rounded-full bg-accent" aria-hidden="true" /> Retrieval-augmented AI for climate and air quality
            </p>
          </Reveal>
          <TextReveal as="h1" className="text-[2.5rem] leading-[1.05] sm:text-[3.75rem]" text="Ask the climate a plain question. See exactly where the answer came from." />
          <Reveal delay={450}>
            <p className="mt-6 max-w-xl text-lg text-muted">
              Most chatbots answer from memory and hope for the best. This one searches a library of environmental science first,
              answers only from what it finds, shows you the passages, and adds today’s weather and air quality for where you are.
            </p>
          </Reveal>
          <Reveal delay={600} className="mt-8 flex flex-wrap gap-3">
            <Link href="/register" className="btn btn-primary px-6 py-3.5">Start asking, it’s free</Link>
            <a href="#how" className="btn btn-ghost px-6 py-3.5">See how it works</a>
          </Reveal>
          <Reveal delay={750}>
            <p className="mt-5 text-sm text-muted">No card, no tracking. Sign in with email or Google.</p>
          </Reveal>
        </div>
        <Reveal from="scale" delay={300} className="flex justify-center lg:justify-end">
          <div style={{ animation: "var(--animate-float)" }}>
            <HeroDemo />
          </div>
        </Reveal>
      </div>
    </section>
  );
}
