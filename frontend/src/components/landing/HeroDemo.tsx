"use client";

import { Check, RotateCcw } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";

const QUESTION = "How dangerous is PM2.5?";
// Taken from data/pollution.txt, the document the real system retrieves for this question.
const ANSWER =
  "PM2.5 particles are fine enough to pass through the nose and throat and reach the alveoli deep in the lungs. From there they can enter the bloodstream and affect other organs.";
const STAGES = ["Embedding the question", "Searching 62 passages", "Merging keyword + meaning results"];

type Phase = "idle" | "typing" | "thinking" | "answering" | "done";

/** A scripted, looping walkthrough of one real question. Clearly labelled as an example. */
export function HeroDemo() {
  const ref = useRef<HTMLDivElement>(null);
  const [phase, setPhase] = useState<Phase>("idle");
  const [typed, setTyped] = useState("");
  const [stage, setStage] = useState(0);
  const [words, setWords] = useState(0);
  const run = useRef(0);

  const cancel = useCallback(() => { run.current++; }, []); // invalidates any running animation

  const play = useCallback(() => {
    const id = ++run.current;
    const live = () => run.current === id;
    const wait = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    (async () => {
      if (reduce) {
        setTyped(QUESTION); setStage(STAGES.length); setWords(ANSWER.split(" ").length); setPhase("done");
        return;
      }
      setPhase("typing"); setTyped(""); setStage(0); setWords(0);
      for (let i = 1; i <= QUESTION.length; i++) {
        await wait(42);
        if (!live()) return;
        setTyped(QUESTION.slice(0, i));
      }
      await wait(350);
      setPhase("thinking");
      for (let s = 1; s <= STAGES.length; s++) {
        await wait(650);
        if (!live()) return;
        setStage(s);
      }
      await wait(350);
      setPhase("answering");
      const total = ANSWER.split(" ").length;
      for (let w = 1; w <= total; w++) {
        await wait(70);
        if (!live()) return;
        setWords(w);
      }
      await wait(300);
      if (live()) setPhase("done");
    })();
  }, []);

  // Start once the card is on screen.
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(([e]) => {
      if (e.isIntersecting) { play(); io.disconnect(); }
    }, { threshold: 0.4 });
    io.observe(el);
    return () => { io.disconnect(); cancel(); };
  }, [play, cancel]);

  const answerWords = ANSWER.split(" ");
  return (
    <div ref={ref} className="glass glass-sheen w-full max-w-lg p-5 sm:p-6" role="img"
      aria-label="Animated example: the question 'How dangerous is PM2.5?' is answered with a cited passage from the library.">
      <div className="mb-4 flex items-center justify-between text-xs text-muted">
        <span className="flex items-center gap-2">
          <span className="flex gap-1.5" aria-hidden="true">
            <i className="size-2.5 rounded-full bg-accent/80" /><i className="size-2.5 rounded-full bg-sand" /><i className="size-2.5 rounded-full bg-primary/60" />
          </span>
          Example, replayed from a real question
        </span>
        <button type="button" onClick={play} aria-label="Replay the example" className="flex items-center gap-1 rounded px-1.5 py-0.5 hover:text-ink">
          <RotateCcw size={13} aria-hidden /> Replay
        </button>
      </div>

      <div className="ml-auto max-w-[85%] rounded-2xl rounded-br-sm bg-sand px-4 py-2.5 text-ink" style={{ minHeight: "2.75rem" }}>
        {typed}
        {phase === "typing" && <span className="streaming-caret" />}
      </div>

      {(phase === "thinking" || phase === "answering" || phase === "done") && (
        <ul className="mt-4 space-y-1.5 text-sm text-muted" aria-hidden="true">
          {STAGES.map((label, i) => (
            <li key={label} className={`flex items-center gap-2 transition-opacity duration-500 ${stage > i ? "opacity-100" : "opacity-30"}`}>
              <span className={`flex size-4 items-center justify-center rounded-full ${stage > i ? "bg-primary text-on-primary" : "border border-line"}`}>
                {stage > i && <Check size={10} strokeWidth={3} />}
              </span>
              {label}
            </li>
          ))}
        </ul>
      )}

      {(phase === "answering" || phase === "done") && (
        <div className="mt-4 border-l-2 border-primary/50 pl-4 text-[0.97rem] leading-relaxed">
          {answerWords.slice(0, words).map((w, i) => (
            <span key={i} className="word-in">{w}{" "}</span>
          ))}
          {phase === "answering" && <span className="streaming-caret" />}
        </div>
      )}

      {phase === "done" && (
        <div className="rise mt-4 flex flex-wrap items-center gap-2 border-t border-line/70 pt-3 text-xs">
          <span className="font-medium text-primary">Sources</span>
          <span className="rounded-full border border-line px-2.5 py-1">pollution.txt · <span className="num">72%</span> match</span>
          <span className="text-muted">+ 4 more passages</span>
        </div>
      )}
    </div>
  );
}
