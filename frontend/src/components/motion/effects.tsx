"use client";

import { useEffect } from "react";
import { motion, useSpring } from "motion/react";
import { useCalm } from "@/lib/calm";

const CARDS = ".panel, .neon, [data-stagger] > *";

/**
 * Motion shared by every page, driven by the markup that is already there:
 * cards rise into view while scrolling, light follows the pointer, and [data-tilt] cards lean towards it.
 */
export function Effects() {
  const calm = useCalm();
  useEffect(() => {
    if (calm) return;
    const known = new WeakSet<Element>();
    const seen = new IntersectionObserver(
      (entries) => {
        entries
          .filter((e) => e.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top || a.boundingClientRect.left - b.boundingClientRect.left)
          .forEach((entry, i) => {
            const card = entry.target as HTMLElement;
            seen.unobserve(card);
            card.style.setProperty("--delay", `${Math.min(i * 65, 420)}ms`);
            card.dataset.reveal = "in";
            const done = () => {
              delete card.dataset.reveal;
              card.style.removeProperty("--delay");
            };
            card.addEventListener("animationend", (e) => e.target === card && done(), { once: true });
            setTimeout(done, 1500); // in case the animation never ran, for example in a hidden tab
          });
      },
      { rootMargin: "0px 0px -6% 0px" },
    );
    const prepare = (root: ParentNode) => {
      for (const card of root.querySelectorAll<HTMLElement>(CARDS)) {
        if (known.has(card) || card.closest("dialog, [data-still]")) continue;
        known.add(card);
        if (card.matches(".panel .panel, .neon .panel")) continue;
        card.dataset.reveal = "wait";
        seen.observe(card);
      }
    };
    prepare(document);
    const added = new MutationObserver((changes) => {
      for (const change of changes) if (change.addedNodes.length) prepare(change.target as Element);
    });
    added.observe(document.body, { childList: true, subtree: true });

    let queued = 0;
    const follow = (e: PointerEvent) => {
      if (queued || e.pointerType === "touch") return;
      const { clientX, clientY, target } = e;
      queued = requestAnimationFrame(() => {
        queued = 0;
        if (!(target instanceof Element)) return;
        for (let card = target.closest<HTMLElement>(".panel, .neon, .cta, [data-tilt]"); card; card = card.parentElement?.closest<HTMLElement>(".panel, .neon, [data-tilt]") ?? null) {
          const box = card.getBoundingClientRect();
          const x = clientX - box.left;
          const y = clientY - box.top;
          card.style.setProperty("--mx", `${x}px`);
          card.style.setProperty("--my", `${y}px`);
          if (card.hasAttribute("data-tilt")) {
            card.style.setProperty("--rx", `${((0.5 - y / box.height) * 9).toFixed(2)}deg`);
            card.style.setProperty("--ry", `${((x / box.width - 0.5) * 9).toFixed(2)}deg`);
          }
        }
      });
    };
    document.addEventListener("pointermove", follow, { passive: true });
    return () => {
      document.removeEventListener("pointermove", follow);
      added.disconnect();
      seen.disconnect();
      document.querySelectorAll<HTMLElement>("[data-reveal]").forEach((card) => delete card.dataset.reveal);
    };
  }, [calm]);
  return null;
}

/** How far down the page you are, as a line of light at the top. */
export function ScrollLight() {
  const scaleX = useSpring(0, { stiffness: 140, damping: 28, restDelta: 0.001 });
  useEffect(() => {
    // Measured here because pages also grow while their data arrives, without anyone scrolling.
    const measure = () => {
      const room = document.documentElement.scrollHeight - window.innerHeight;
      scaleX.set(room > 40 ? Math.min(1, window.scrollY / room) : 0);
    };
    const size = new ResizeObserver(measure);
    size.observe(document.body);
    window.addEventListener("scroll", measure, { passive: true });
    return () => {
      size.disconnect();
      window.removeEventListener("scroll", measure);
    };
  }, [scaleX]);
  return <motion.div aria-hidden style={{ scaleX }} className="from-solar via-infrared to-violet fixed inset-x-0 top-0 z-50 h-[3px] origin-left bg-linear-to-r shadow-[0_0_14px_var(--color-infrared)]" />;
}
