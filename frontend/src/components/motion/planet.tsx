"use client";

import { usePathname } from "next/navigation";
import { motion, useScroll, useTransform } from "motion/react";
import { useCalm } from "@/lib/calm";

const SKIES: [string, string, string, string][] = [
  ["/match", "#ff315a", "#c13cff", "#ffc928"],
  ["/jobs", "#ff315a", "#c13cff", "#ffc928"],
  ["/compare", "#ff6a1a", "#ff315a", "#ffc928"],
  ["/learn", "#ffc928", "#ff6a1a", "#ff5e78"],
  ["/interviews", "#c13cff", "#ff315a", "#ffc928"],
  ["/companies", "#ff6a1a", "#c13cff", "#ffc928"],
  ["/progress", "#ff5e78", "#ff6a1a", "#c13cff"],
  ["/bookmarks", "#c13cff", "#ff5e78", "#ffc928"],
];

/** Every page has a planet of its own behind its title, with a moon on the orbit of the logo. */
export function Planet() {
  const path = usePathname();
  const calm = useCalm();
  const { scrollY } = useScroll();
  const y = useTransform(scrollY, [0, 500], [0, 110]);
  const [, from, to, moon] = SKIES.find(([prefix]) => path.startsWith(prefix)) ?? ["", "#c13cff", "#ff6a1a", "#ffc928"];
  return (
    <motion.svg aria-hidden viewBox="0 0 320 240" style={calm ? undefined : { y }} className="planet pointer-events-none absolute -top-20 right-0 -z-10 w-64 opacity-45 sm:-top-24 sm:right-4 sm:w-96 sm:opacity-80">
      <defs>
        <radialGradient id="planet-body" cx="32%" cy="26%" r="85%">
          <stop offset="0" stopColor={to} />
          <stop offset="0.45" stopColor={from} stopOpacity="0.75" />
          <stop offset="1" stopColor="#080611" />
        </radialGradient>
        <linearGradient id="planet-ring" gradientUnits="userSpaceOnUse" x1="31" x2="299" y1="0" y2="0">
          <stop offset="0" stopColor={moon} stopOpacity="0" />
          <stop offset="0.5" stopColor={moon} />
          <stop offset="1" stopColor={from} stopOpacity="0" />
        </linearGradient>
        <radialGradient id="planet-halo">
          <stop offset="0.55" stopColor={from} stopOpacity="0.42" />
          <stop offset="1" stopColor={from} stopOpacity="0" />
        </radialGradient>
      </defs>
      <circle cx="165" cy="112" r="108" fill="url(#planet-halo)" className="planet-halo" />
      <g transform="rotate(-18 165 112)" fill="none" stroke="url(#planet-ring)" strokeLinecap="round">
        <path d="M47 112 A118 27 0 0 1 283 112" strokeWidth="2" opacity="0.55" />
        <path d="M31 112 A134 34 0 0 1 299 112" strokeWidth="1" opacity="0.35" />
      </g>
      <circle cx="165" cy="112" r="62" fill="url(#planet-body)" />
      <g transform="rotate(-18 165 112)">
        <g fill="none" stroke="url(#planet-ring)" strokeLinecap="round">
          <path d="M47 112 A118 27 0 0 0 283 112" strokeWidth="3" />
          <path d="M31 112 A134 34 0 0 0 299 112" strokeWidth="1.2" opacity="0.6" />
        </g>
        <circle r="5.5" fill={moon} className="planet-moon">
          {!calm && <animateMotion dur="9s" repeatCount="indefinite" path="M47 112 A118 27 0 0 0 283 112" keyPoints="0;1" keyTimes="0;1" calcMode="linear" />}
        </circle>
      </g>
    </motion.svg>
  );
}
