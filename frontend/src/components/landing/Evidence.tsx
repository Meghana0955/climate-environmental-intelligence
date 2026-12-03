import { Reveal, TextReveal } from "@/components/motion";

const rows = [
  { label: "Right passage ranked #1", vector: 69.7, hybrid: 75.8 },
  { label: "In the top 3", vector: 90.9, hybrid: 93.9 },
  { label: "In the top 5", vector: 97.0, hybrid: 97.0 },
];

function Bar({ value, tone }: { value: number; tone: "muted" | "primary" }) {
  return (
    <div className="flex items-center gap-3">
      <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-line/70">
        <div
          className={`bar-fill h-full rounded-full ${tone === "primary" ? "bg-primary" : "bg-muted/60"}`}
          style={{ ["--w" as string]: `${value}%` }}
        />
      </div>
      <span className="num w-14 text-right text-sm">{value.toFixed(1)}%</span>
    </div>
  );
}

export function Evidence() {
  return (
    <section id="evidence" className="mx-auto max-w-6xl scroll-mt-20 px-5 py-24 sm:px-8">
      <div className="grid gap-12 lg:grid-cols-[0.9fr_1.1fr] lg:items-center">
        <div>
          <Reveal><p className="mb-3 text-sm font-medium uppercase tracking-[0.14em] text-accent-text">Measured, not claimed</p></Reveal>
          <TextReveal as="h2" className="text-[2.25rem] sm:text-5xl" text="We tested the search, and kept the result honest." />
          <Reveal delay={250}>
            <p className="mt-5 text-muted">
              33 hand-written questions, each paired with a phrase that must appear in a retrieved passage. We compared meaning-only search
              with the merged keyword + meaning search used here.
            </p>
            <p className="mt-4 text-sm text-muted">
              <strong className="font-semibold text-ink">Read it carefully:</strong> 33 questions is small (one question is about 3 points),
              and the keyword weight was chosen on this same set. Treat the gain as encouraging, not proven. Merging the two
              rankings with equal weight did <em>not</em> beat meaning-only at rank 1, which is why the weight exists.
            </p>
          </Reveal>
        </div>

        <Reveal className="glass p-6 sm:p-8">
          <div className="mb-6 flex flex-wrap gap-5 text-sm">
            <span className="flex items-center gap-2"><i className="size-3 rounded-full bg-muted/60" />Meaning only</span>
            <span className="flex items-center gap-2"><i className="size-3 rounded-full bg-primary" />Meaning + keywords</span>
          </div>
          <div className="space-y-7">
            {rows.map((r) => (
              <div key={r.label}>
                <p className="mb-2 font-medium">{r.label}</p>
                <div className="space-y-2"><Bar value={r.vector} tone="muted" /><Bar value={r.hybrid} tone="primary" /></div>
              </div>
            ))}
          </div>
          <p className="num mt-7 border-t border-line pt-4 text-sm text-muted">Mean reciprocal rank: 0.818 → 0.851</p>
        </Reveal>
      </div>
    </section>
  );
}
