import { CountUp, Reveal } from "@/components/motion";

const stats = [
  { node: <CountUp value={62} />, label: "passages in the library", note: "from 7 documents, 600-character pieces" },
  { node: <CountUp value={384} />, label: "numbers describe each passage", note: "its meaning as a vector" },
  { node: <CountUp value={75.8} decimals={1} suffix="%" />, label: "right passage ranked first", note: "on our own 33-question test" },
  { node: <span className="num">0</span>, label: "paid services needed", note: "runs on free tiers" },
];

export function Stats() {
  return (
    <section aria-label="At a glance" className="border-y border-line bg-surface/50">
      <div className="mx-auto grid max-w-6xl grid-cols-2 gap-y-8 px-5 py-10 sm:px-8 lg:grid-cols-4">
        {stats.map((s, i) => (
          <Reveal key={s.label} delay={i * 90} className="border-l border-line pl-5">
            <p className="font-display text-[2.5rem] leading-none text-primary">{s.node}</p>
            <p className="mt-2 font-medium">{s.label}</p>
            <p className="text-sm text-muted">{s.note}</p>
          </Reveal>
        ))}
      </div>
    </section>
  );
}
