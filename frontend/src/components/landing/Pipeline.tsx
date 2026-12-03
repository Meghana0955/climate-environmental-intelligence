import { Binary, GitMerge, MessageSquareText, Radio, ScanSearch, ShieldQuestion, Sparkles, CloudSun } from "lucide-react";
import { Reveal, TextReveal } from "@/components/motion";

const steps = [
  {
    icon: MessageSquareText, title: "You ask a question",
    body: "Your question travels to our API over the same website, carrying your private session cookie. Each account is limited to 12 questions a minute and 150 a day so nobody can drain the shared AI quota.",
    tech: "POST /api/chats/{id}/messages · httpOnly cookie · rate limit 12/min, 150/day per user",
  },
  {
    icon: Binary, title: "Words become numbers",
    body: "The question is turned into a list of 384 numbers that capture its meaning. That is why “how harmful are tiny particles?” can match a passage about PM2.5 even though they share almost no words. This runs on our own server, so your question is not sent to a third party for this step.",
    tech: "all-MiniLM-L6-v2 · fastembed (ONNX runtime) · 384 dimensions",
  },
  {
    icon: ScanSearch, title: "Two searches run side by side",
    body: "A meaning search finds passages whose numbers sit closest to the question’s. A keyword search finds passages containing the exact words, which catches names and figures like “Kigali Amendment” or “45 μg/m³” that meaning search can blur. Each returns its best 20.",
    tech: "pgvector cosine distance on an HNSW index · Postgres full-text search (tsvector + GIN)",
  },
  {
    icon: GitMerge, title: "The results are merged",
    body: "Both rankings are combined with reciprocal rank fusion: a passage near the top of both lists wins. Keyword matches count half as much, because plain keyword ranking over-rewards common words. The best 5 passages go forward.",
    tech: "score = weight ÷ (60 + rank) · keyword weight 0.5 · top 5 of 62 passages",
  },
  {
    icon: ShieldQuestion, title: "It decides whether it can answer",
    body: "If even the best passage is not similar enough to your question, the app says so and stops. It never calls the AI to improvise an answer from nothing. That is why asking for a pizza recipe gets a polite refusal instead of an invention.",
    tech: "best cosine similarity < 0.30 → refuse, no model call",
  },
  {
    icon: CloudSun, title: "Live readings are added for the place you mean",
    body: "If your question names a place (“is the air safe in Lincoln today?”), that place is looked up; otherwise your selected or current location is used. Today’s temperature, wind, humidity and air quality are fetched and attached, clearly labelled as live measurements rather than library facts.",
    tech: "Open-Meteo forecast + air-quality APIs · no key required",
  },
  {
    icon: Sparkles, title: "The model answers plainly, from your sources",
    body: "The passages, live readings and your question go to Google Gemini, with an air-quality guide and instructions to answer directly first (for example, yes, no or it depends), explain why in plain language, use only what was supplied, say which place the readings are for, and cite file names.",
    tech: "Gemini Flash · Interactions API · nothing stored by Google · up to 2,048 tokens · free tier",
  },
  {
    icon: Radio, title: "It streams back, with receipts",
    body: "Words arrive as they are written. The passages used, with how closely each matched, are saved alongside the answer so your history always shows where it came from.",
    tech: "server-sent events · sources stored as JSON with each message in Postgres",
  },
];

export function Pipeline() {
  return (
    <section id="how" className="mx-auto max-w-6xl scroll-mt-20 px-5 py-24 sm:px-8">
      <div className="grid gap-12 lg:grid-cols-[0.8fr_1.2fr]">
        <div className="lg:sticky lg:top-28 lg:self-start">
          <Reveal><p className="mb-3 text-sm font-medium uppercase tracking-[0.14em] text-accent-text">How an answer is made</p></Reveal>
          <TextReveal as="h2" className="text-[2.25rem] sm:text-5xl" text="Eight steps between your question and the answer." />
          <Reveal delay={300}>
            <p className="mt-5 text-muted">
              Nothing here is hidden. This is the actual path every question takes, with the real settings the code uses.
            </p>
          </Reveal>
        </div>

        <ol className="relative space-y-10 border-l border-line pl-8 sm:pl-10">
          {steps.map((s, i) => (
            <Reveal as="li" key={s.title} delay={80} className="relative">
              <span className="absolute -left-[2.9rem] top-0 flex size-9 items-center justify-center rounded-full border border-line bg-bg text-primary shadow-sm sm:-left-[3.4rem]"
                aria-hidden="true">
                <s.icon size={17} />
              </span>
              <p className="num text-sm text-muted">Step {i + 1}</p>
              <h3 className="mt-1 text-2xl">{s.title}</h3>
              <p className="mt-2 text-muted">{s.body}</p>
              <p className="mt-3 rounded-lg border border-line bg-surface px-3 py-2 font-mono text-[0.78rem] leading-relaxed text-ink/80">{s.tech}</p>
            </Reveal>
          ))}
        </ol>
      </div>
    </section>
  );
}
