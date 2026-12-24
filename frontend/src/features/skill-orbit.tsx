"use client";

import clsx from "clsx";
import { useInView } from "motion/react";
import Link from "next/link";
import { useRef, useState } from "react";

export interface OrbitSkill {
  skill: string;
  name: string;
  level: number;
  level_name: string;
  status: "assessed" | "evidence" | "claimed";
}

const COLORS = { assessed: "var(--color-solar)", evidence: "var(--color-violet)", claimed: "#8d7fa3" };
const PROOF = { assessed: "checked", evidence: "backed by your work", claimed: "your own rating" };
const levelText = (s: OrbitSkill) => (s.level ? s.level_name : "not confirmed yet");
const RADII = [48, 40, 31, 22, 14];

/**
 * Skills as moons around the goal. The closer a skill, the stronger it is, and its light says how well it is supported.
 * The same facts are listed below the map for everyone who prefers reading.
 */
export function SkillOrbit({ skills, goal }: { skills: OrbitSkill[]; goal: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const visible = useInView(ref, { once: true, margin: "-80px" });
  const [picked, setPicked] = useState<string>("");
  const shown = skills.slice(0, 32);
  const rings = [0, 1, 2, 3, 4].map((level) => shown.filter((s) => s.level === level));
  const current = shown.find((s) => s.skill === picked);
  return (
    <div className="grid items-center gap-6 md:grid-cols-[minmax(0,26rem)_1fr]">
      <div ref={ref} className="relative mx-auto aspect-square w-full max-w-104">
        {[0, 1, 2, 3, 4].map((level) => (
          <span
            key={level}
            aria-hidden
            className={clsx("absolute rounded-full border transition-all duration-1000", current?.level === level ? "border-solar/80 shadow-[0_0_30px_-4px_var(--color-molten)]" : level ? "border-violet/30" : "border-line border-dashed")}
            style={{ inset: `${50 - (RADII[level] ?? 0)}%`, transform: visible ? "scale(1)" : "scale(0.4)", opacity: visible ? 1 : 0, transitionDelay: `${(4 - level) * 110}ms` }}
          />
        ))}
        <span aria-hidden className="from-solar via-infrared to-violet absolute inset-[43%] rounded-full bg-linear-to-br shadow-[0_0_60px_6px_var(--color-infrared)]" />
        {rings.map((ring, level) => {
          return (
            <ul key={level} className="orbit-ring absolute inset-0" style={{ animationDuration: `${70 + level * 26}s`, animationDirection: level % 2 ? "normal" : "reverse" }}>
              {ring.map((s, i) => {
                const angle = (i / ring.length) * 2 * Math.PI + level * 0.9;
                const radius = visible ? (RADII[level] ?? 40) : 4;
                return (
                  <li
                    key={s.skill}
                    className="absolute transition-all duration-[1300ms] ease-[cubic-bezier(0.16,1,0.3,1)]"
                    style={{ left: `${50 + radius * Math.cos(angle)}%`, top: `${50 + radius * Math.sin(angle)}%`, transitionDelay: `${250 + i * 60}ms`, opacity: visible ? 1 : 0 }}
                  >
                    <Link
                      href={`/learn/${s.skill}`}
                      aria-label={`${s.name}, ${levelText(s)}, ${PROOF[s.status]}`}
                      onPointerEnter={() => setPicked(s.skill)}
                      onFocus={() => setPicked(s.skill)}
                      className="absolute grid size-8 -translate-1/2 place-items-center rounded-full transition-transform duration-300 hover:scale-160 focus-visible:scale-160"
                    >
                      <span
                        className="block rounded-full"
                        style={{ width: 8 + level * 2.5, height: 8 + level * 2.5, border: `2px solid ${COLORS[s.status]}`, background: level ? COLORS[s.status] : "var(--color-surface)", boxShadow: `0 0 14px 2px ${COLORS[s.status]}` }}
                      />
                    </Link>
                  </li>
                );
              })}
            </ul>
          );
        })}
      </div>
      <div>
        <div className="min-h-28" aria-live="polite">
          {current ? (
            <div key={current.skill} className="animate-rise">
              <p className="font-display text-3xl font-semibold">{current.name}</p>
              <p className="text-muted mt-1.5 text-lg">
                {levelText(current)}, {PROOF[current.status]}
              </p>
            </div>
          ) : (
            <div>
              <p className="font-display text-3xl font-semibold">Your skills around {goal}</p>
              <p className="text-muted mt-1.5 text-lg">The closer to the middle, the stronger the skill. Point at one to see it, or open its lesson.</p>
            </div>
          )}
        </div>
        <ul className="mt-6 space-y-2.5">
          {(Object.keys(COLORS) as (keyof typeof COLORS)[]).map((key) => (
            <li key={key} className="flex items-center gap-3">
              <span aria-hidden className="size-3 rounded-full" style={{ background: COLORS[key], boxShadow: `0 0 12px ${COLORS[key]}` }} />
              {{ assessed: "Checked", evidence: "Backed by your work", claimed: "Your own rating" }[key]}
              <span className="text-muted ml-auto tabular-nums">{shown.filter((s) => s.status === key).length}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
