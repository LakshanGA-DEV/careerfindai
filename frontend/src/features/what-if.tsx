"use client";

import { ArrowRight, TrendingUp } from "lucide-react";
import Link from "next/link";
import { CountUp } from "@/components/motion/count-up";
import { Disclosure, Neon, Panel } from "@/components/ui/basics";
import { READINESS } from "@/features/jobs";
import { plural } from "@/lib/format";
import type { Boosts, MatchDetail, SkillImpact } from "@/lib/types";
import { useData } from "@/lib/use-data";

/** The score you have and the part that one skill would add. */
function GainBar({ from, to }: { from: number; to: number }) {
  return (
    <span className="bg-line/70 relative block h-2.5 overflow-hidden rounded-full" aria-hidden>
      <span className="bg-violet/60 absolute inset-y-0 left-0 rounded-l-full" style={{ width: `${from}%` }} />
      <span className="from-solar to-infrared absolute inset-y-0 rounded-r-full bg-linear-to-r shadow-[0_0_14px_var(--color-molten)]" style={{ left: `${from}%`, width: `${to - from}%` }} />
    </span>
  );
}

const effort = (low: number, high: number) => (high <= 1 ? "a short check" : `about ${Math.max(1, low)}-${high} hours`);

export function RaiseScore({ match, boosts }: { match: MatchDetail["match"]; boosts: Boosts }) {
  if (!boosts.skills.length) return null;
  return (
    <Panel>
      <h2 className="flex items-center gap-2.5 text-xl font-semibold">
        <TrendingUp className="text-solar size-5" aria-hidden /> How to raise this score
      </h2>
      <p className="text-muted mt-1 text-sm">The same calculation, run again as if you had learned the skill and confirmed it with a check.</p>
      <ul className="mt-4 space-y-4">
        {boosts.skills.map((b) => (
          <li key={b.skill}>
            <div className="mb-1.5 flex items-baseline justify-between gap-3">
              <span>
                <Link href={`/learn/${b.skill}`} className="font-medium hover:underline">
                  {b.known ? `Confirm ${b.name}` : b.name}
                </Link>{" "}
                <span className="text-muted text-sm">{b.known ? "with a check" : effort(b.hours_low, b.hours_high)}</span>
              </span>
              <span className="text-solar shrink-0 font-semibold">
                {match.score} to {b.score}
                {b.readiness !== match.readiness && <span className="text-soft font-medium">, {READINESS[b.readiness].name}</span>}
              </span>
            </div>
            <GainBar from={match.score} to={b.score} />
          </li>
        ))}
      </ul>
      {boosts.together && (
        <p className="border-line/70 mt-5 border-t pt-4">
          Together, {new Intl.ListFormat("en").format(boosts.together.skills)} would bring you to <strong className="text-solar">{boosts.together.score}</strong>
          {boosts.together.readiness !== match.readiness && `, which is ${READINESS[boosts.together.readiness].name}`}.
        </p>
      )}
    </Panel>
  );
}

export function SkillImpactPanel() {
  const { data } = useData<SkillImpact>("/skill-impact");
  if (!data?.skills.length) return null;
  // When no single skill moves a job to a better group, the list shows how much each one adds instead.
  const opens = data.skills.some((s) => s.moved > 0);
  const size = (s: SkillImpact["skills"][number]) => (opens ? s.moved : s.average_gain);
  const most = Math.max(...data.skills.map(size));
  return (
    <Neon tone="violet" className="mb-5 p-5 sm:p-6">
      <h2 className="text-2xl font-semibold">{opens ? "Skills that open the most jobs" : "Skills that raise your scores the most"}</h2>
      <p className="text-muted mt-1">
        Tested one at a time on {plural(data.considered, "open job")} {data.local ? "in your country and direction" : "in your direction, in every country"}.{" "}
        {opens ? "A job counts when it moves to a better group." : "No single skill moves a job to a better group yet, so these are the average points each one adds."}
      </p>
      <ul className="mt-4 space-y-2">
        {data.skills.map((s) => (
          <li key={s.skill}>
            <Disclosure
              title={
                <span className="flex items-center gap-4">
                  <span className="text-solar font-display w-9 shrink-0 text-right text-2xl font-semibold tabular-nums">
                    <CountUp value={Math.round(size(s))} />
                  </span>
                  <span className="min-w-0">
                    {s.name}
                    <span className="bg-line/70 mt-1.5 block h-1.5 w-28 overflow-hidden rounded-full sm:w-44" aria-hidden>
                      <span className="from-solar to-infrared block h-full rounded-full bg-linear-to-r" style={{ width: `${(100 * size(s)) / most}%` }} />
                    </span>
                  </span>
                </span>
              }
              hint={`${opens ? (s.moved === 1 ? "job closer" : "jobs closer") : "points on average"}, ${effort(s.hours_low, s.hours_high)}`}
            >
              <p>
                {plural(s.jobs, "job asks", "jobs ask")} for it. Their scores would rise by {s.average_gain} points on average.
              </p>
              {s.examples.length > 0 && (
                <ul className="mt-3 space-y-2">
                  {s.examples.map((e) => (
                    <li key={e.id} className="flex flex-wrap items-baseline justify-between gap-x-4">
                      <Link href={`/jobs/${e.id}`} className="font-medium hover:underline">
                        {e.title}, {e.company}
                      </Link>
                      <span className="text-muted text-sm">
                        {e.score} to {e.after}, {READINESS[e.readiness].name}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
              <Link href={`/learn/${s.skill}`} className="text-solar mt-3 inline-flex min-h-11 items-center gap-1.5 font-medium hover:underline">
                Learn {s.name} <ArrowRight className="size-4" aria-hidden />
              </Link>
            </Disclosure>
          </li>
        ))}
      </ul>
    </Neon>
  );
}
