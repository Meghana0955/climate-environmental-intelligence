"use client";

import { createElement, useEffect, useRef, useState } from "react";

/** Returns a ref and whether the element has scrolled into view (once). */
function useInView<T extends HTMLElement>(threshold = 0.15) {
  const ref = useRef<T>(null);
  const [seen, setSeen] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (typeof IntersectionObserver === "undefined") {
      const id = requestAnimationFrame(() => setSeen(true));
      return () => cancelAnimationFrame(id);
    }
    const io = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setSeen(true);
          io.disconnect();
        }
      },
      { threshold, rootMargin: "0px 0px -8% 0px" },
    );
    io.observe(el);
    return () => io.disconnect();
  }, [threshold]);
  return [ref, seen] as const;
}

type Tag = "div" | "section" | "li" | "p" | "span" | "article";

/** Fades and slides its children in when scrolled into view. */
export function Reveal({
  children, delay = 0, from, as = "div", className = "",
}: {
  children: React.ReactNode;
  delay?: number;
  from?: "left" | "right" | "scale";
  as?: Tag;
  className?: string;
}) {
  const [ref, seen] = useInView<HTMLElement>();
  return createElement(
    as,
    {
      ref,
      "data-from": from,
      className: `reveal ${seen ? "is-visible" : ""} ${className}`,
      style: { "--d": `${delay}ms` } as React.CSSProperties,
    },
    children,
  );
}

/** Reveals a heading word by word (staggered, blur to sharp) when scrolled into view. */
export function TextReveal({
  text, as = "span", className = "", delay = 0,
}: {
  text: string;
  as?: "h1" | "h2" | "h3" | "p" | "span";
  className?: string;
  delay?: number;
}) {
  const [ref, seen] = useInView<HTMLElement>(0.2);
  const words = text.split(" ");
  return createElement(
    as,
    {
      ref,
      className: `text-reveal ${seen ? "is-visible" : ""} ${className}`,
      style: { "--d": `${delay}ms` } as React.CSSProperties,
      "aria-label": text,
    },
    words.map((w, i) => (
      <span key={i} aria-hidden="true">
        <span className="word" style={{ "--i": i } as React.CSSProperties}>{w}</span>
        {i < words.length - 1 ? " " : ""}
      </span>
    )),
  );
}

/** Counts up to `value` once visible. Shows the final number straight away if motion is reduced. */
export function CountUp({
  value, decimals = 0, suffix = "", duration = 1400,
}: { value: number; decimals?: number; suffix?: string; duration?: number }) {
  const [ref, seen] = useInView<HTMLSpanElement>(0.4);
  const [shown, setShown] = useState(0);

  useEffect(() => {
    if (!seen) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let raf = 0;
    const start = performance.now();
    const tick = (now: number) => {
      const t = reduce ? 1 : Math.min(1, (now - start) / duration);
      setShown(value * (1 - Math.pow(1 - t, 3)));
      if (t < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [seen, value, duration]);

  return <span ref={ref} className="num">{shown.toFixed(decimals)}{suffix}</span>;
}
