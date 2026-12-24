"use client";

import { animate, useInView } from "motion/react";
import { useEffect, useRef, useState } from "react";
import { useCalm } from "@/lib/calm";

/** Counts to a value when it scrolls into view. Screen readers get the final value at once. */
export function CountUp({ value, suffix = "", className, delay = 0 }: { value: number; suffix?: string; className?: string; delay?: number }) {
  const ref = useRef<HTMLSpanElement>(null);
  const visible = useInView(ref, { once: true });
  const calm = useCalm();
  const [shown, setShown] = useState(0);
  const from = useRef(0);
  useEffect(() => {
    if (!visible || calm) return;
    const run = animate(from.current, value, {
      duration: 1.1,
      delay,
      ease: [0.16, 1, 0.3, 1],
      onUpdate: (v) => {
        from.current = v;
        setShown(v);
      },
    });
    return () => run.stop();
  }, [visible, value, calm, delay]);
  const text = Math.round(calm ? value : shown).toLocaleString("en-IN");
  return (
    <span ref={ref} className={className}>
      <span aria-hidden className="tabular-nums">
        {text}
        {suffix}
      </span>
      <span className="sr-only">
        {value.toLocaleString("en-IN")}
        {suffix}
      </span>
    </span>
  );
}
