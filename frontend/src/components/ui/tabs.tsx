"use client";

import clsx from "clsx";
import { motion } from "motion/react";
import Link from "next/link";
import { useEffect, useRef } from "react";

/** Links between views. The light slides from the old choice to the new one. */
export function Tabs({ label, items, current }: { label: string; items: { href: string; label: string; key: string }[]; current: string }) {
  const bar = useRef<HTMLElement>(null);
  // On a phone the chosen view can lie outside the bar, so it is brought into sight.
  useEffect(() => {
    const on = bar.current?.querySelector<HTMLElement>("[aria-current]");
    if (bar.current && on) bar.current.scrollLeft = on.offsetLeft - (bar.current.clientWidth - on.offsetWidth) / 2;
  }, [current]);
  return (
    <nav ref={bar} aria-label={label} className="border-line relative mb-6 flex gap-1 overflow-x-auto border-b">
      {items.map((item) => {
        const on = item.key === current;
        return (
          <Link key={item.key} href={item.href} aria-current={on ? "page" : undefined} className={clsx("relative min-h-12 px-4 py-3 font-medium whitespace-nowrap transition-colors", on ? "text-soft" : "text-muted hover:text-soft")}>
            {on && (
              <motion.span
                layoutId={`tab-${label}`}
                transition={{ type: "spring", stiffness: 420, damping: 34 }}
                className="from-solar to-infrared absolute inset-x-2 bottom-0 h-[3px] rounded-full bg-linear-to-r shadow-[0_0_16px_var(--color-molten)]"
                aria-hidden
              />
            )}
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}
