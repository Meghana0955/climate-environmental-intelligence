import { Reveal, TextReveal } from "@/components/motion";

const limits = [
  "The library is small: 7 documents, 62 passages. If a topic isn’t in it, the answer will say so rather than guess.",
  "It is not a medical or legal adviser. Health tips on the dashboard are general guidance only.",
  "Air-quality bands follow WHO guideline values and are illustrative, so check your local authority for official AQI.",
  "The search test used 33 questions written by the builder, which is useful but not independent.",
  "On the free hosting tier the first request after a quiet spell can take about a minute.",
];

export function Limits() {
  return (
    <section className="mx-auto max-w-4xl px-5 py-24 sm:px-8">
      <Reveal><p className="mb-3 text-sm font-medium uppercase tracking-[0.14em] text-accent-text">Honest limits</p></Reveal>
      <TextReveal as="h2" className="text-[2.25rem] sm:text-5xl" text="What it can’t do." />
      <ul className="mt-10 divide-y divide-line border-y border-line">
        {limits.map((l, i) => (
          <Reveal as="li" key={l} delay={i * 60} className="flex gap-4 py-4">
            <span className="num mt-0.5 text-sm text-accent-text">{String(i + 1).padStart(2, "0")}</span>
            <span>{l}</span>
          </Reveal>
        ))}
      </ul>
    </section>
  );
}
