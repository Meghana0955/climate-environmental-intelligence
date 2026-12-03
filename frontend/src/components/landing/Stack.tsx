import { Reveal, TextReveal } from "@/components/motion";

const stack = [
  ["Next.js 16 + TypeScript", "The interface. /api calls are proxied to the backend so login cookies stay first-party."],
  ["FastAPI (Python 3.12)", "The API: auth, retrieval, streaming, rate limits. Typed, tested, and auto-documented."],
  ["PostgreSQL + pgvector", "One database for users, chats and the vector index, so there is one thing to run and back up."],
  ["fastembed (ONNX)", "Turns text into vectors without PyTorch, keeping the server small enough for a free tier."],
  ["Google Gemini", "Writes the final answer from the retrieved passages, streamed word by word."],
  ["Open-Meteo", "Free, key-less weather, air quality and city search."],
];

export function Stack() {
  return (
    <section className="border-y border-line bg-surface/50 py-24">
      <div className="mx-auto max-w-6xl px-5 sm:px-8">
        <Reveal><p className="mb-3 text-sm font-medium uppercase tracking-[0.14em] text-accent-text">Under the hood</p></Reveal>
        <TextReveal as="h2" className="max-w-3xl text-[2.25rem] sm:text-5xl" text="The pieces, and why each one is there." />
        <dl className="mt-12 grid gap-px overflow-hidden rounded-2xl border border-line bg-line sm:grid-cols-2 lg:grid-cols-3">
          {stack.map(([name, why], i) => (
            <Reveal key={name} delay={(i % 3) * 90} className="bg-bg p-6">
              <dt className="font-display text-xl">{name}</dt>
              <dd className="mt-2 text-[0.95rem] text-muted">{why}</dd>
            </Reveal>
          ))}
        </dl>
      </div>
    </section>
  );
}
