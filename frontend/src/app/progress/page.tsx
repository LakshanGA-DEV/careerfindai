"use client";

import { BadgeCheck, ChartNoAxesColumnIncreasing, Flame, Route, Trophy } from "lucide-react";
import Link from "next/link";
import { useInView } from "motion/react";
import { useRef, useState } from "react";
import { CountUp } from "@/components/motion/count-up";
import { SkillOrbit } from "@/features/skill-orbit";
import { Badge, EmptyState, ErrorState, LinkButton, Loading, Neon, PageHeader, Panel, ProgressBar } from "@/components/ui/basics";
import { Private } from "@/features/private";
import { capital, plural, shortDate } from "@/lib/format";
import type { Dashboard } from "@/lib/types";
import { useData } from "@/lib/use-data";

interface Progress {
  streak: number;
  skills: { skill: string; name: string; claimed: number; assessed: number | null; status: "assessed" | "evidence" | "claimed"; level_name: string }[];
  assessments: { skill: string; name: string; score: number; at: string }[];
  improvement: { skill: string; name: string; first: number; latest: number; attempts: number }[];
  interviews: { id: string; mode: string; score: number; at: string }[];
  activity: { week: string; count: number }[];
  plan: { progress: number; done: number; total: number; phases: { name: string; status: string }[] } | null;
  applications: Record<string, number>;
  note: string;
}

const weekLabel = (iso: string) => new Date(`${iso}T00:00:00Z`).toLocaleDateString("en", { day: "numeric", month: "short", timeZone: "UTC" });

function Activity({ rows }: { rows: Progress["activity"] }) {
  const ref = useRef<HTMLElement>(null);
  const visible = useInView(ref, { once: true });
  const [picked, setPicked] = useState<number | null>(null);
  const most = Math.max(4, ...rows.map((r) => r.count));
  const row = picked === null ? null : rows[picked];
  return (
    <figure ref={ref}>
      <p className="text-muted mb-2 h-6 text-sm" aria-hidden>
        {row ? `Week of ${weekLabel(row.week)}: ${plural(row.count, "activity", "activities")}` : ""}
      </p>
      <div className="flex h-48 items-end gap-2" aria-hidden onPointerLeave={() => setPicked(null)}>
        {rows.map((r, i) => (
          <div key={r.week} onPointerEnter={() => setPicked(i)} className="group flex h-full flex-1 flex-col justify-end gap-1.5 text-center">
            <span className="text-sm font-semibold">{r.count ? <CountUp value={r.count} delay={i * 0.06} /> : ""}</span>
            <div
              className="from-violet via-infrared to-solar mx-auto w-full max-w-14 origin-bottom rounded-t-lg bg-linear-to-t transition-[transform,filter,box-shadow] duration-700 ease-[cubic-bezier(0.16,1,0.3,1)] group-hover:shadow-[0_0_26px_var(--color-infrared)] group-hover:brightness-125"
              style={{ height: `${Math.max(2, (100 * r.count) / most)}%`, opacity: r.count ? 1 : 0.28, transform: visible ? "scaleY(1)" : "scaleY(0)", transitionDelay: visible && picked === null ? `${i * 70}ms` : "0ms" }}
            />
            <span className={picked === i ? "text-soft text-xs whitespace-nowrap" : "text-muted text-xs whitespace-nowrap"}>{weekLabel(r.week)}</span>
          </div>
        ))}
      </div>
      <figcaption className="sr-only">Learning activities per week: {rows.map((r) => `${weekLabel(r.week)}: ${r.count}`).join(", ")}</figcaption>
    </figure>
  );
}

/** Scores over time. The line draws itself, and the exact numbers are listed below it. */
function ScoreLine({ rows }: { rows: { score: number; at: string }[] }) {
  const ref = useRef<SVGSVGElement>(null);
  const visible = useInView(ref, { once: true });
  if (rows.length < 2) return null;
  const x = (i: number) => 28 + (i * 548) / (rows.length - 1);
  const y = (score: number) => 138 - score * 1.2;
  const line = rows.map((r, i) => `${i ? "L" : "M"}${x(i)} ${y(r.score)}`).join(" ");
  return (
    <svg ref={ref} viewBox="0 0 600 160" className="mt-3 w-full overflow-visible" role="img" aria-label={`Scores over time: ${rows.map((r) => r.score).join(", ")}`}>
      <defs>
        <linearGradient id="score-line">
          <stop offset="0" stopColor="var(--color-violet)" />
          <stop offset="0.5" stopColor="var(--color-infrared)" />
          <stop offset="1" stopColor="var(--color-solar)" />
        </linearGradient>
        <linearGradient id="score-area" x2="0" y2="1">
          <stop offset="0" stopColor="var(--color-infrared)" stopOpacity="0.4" />
          <stop offset="1" stopColor="var(--color-infrared)" stopOpacity="0" />
        </linearGradient>
      </defs>
      {[0, 50, 100].map((v) => (
        <g key={v}>
          <line x1="28" x2="576" y1={y(v)} y2={y(v)} stroke="var(--color-line)" strokeDasharray={v ? "3 5" : undefined} />
          <text x="0" y={y(v) + 4} fill="var(--color-muted)" fontSize="12">
            {v}
          </text>
        </g>
      ))}
      <path d={`${line} L${x(rows.length - 1)} ${y(0)} L${x(0)} ${y(0)} Z`} fill="url(#score-area)" className="transition-opacity delay-700 duration-1000" style={{ opacity: visible ? 1 : 0 }} />
      <path
        d={line}
        pathLength={1}
        fill="none"
        stroke="url(#score-line)"
        strokeWidth="3.5"
        strokeLinejoin="round"
        strokeLinecap="round"
        strokeDasharray="1"
        strokeDashoffset={visible ? 0 : 1}
        className="transition-[stroke-dashoffset] duration-[1600ms] ease-out"
        style={{ filter: "drop-shadow(0 0 7px var(--color-infrared))" }}
      />
      {rows.map((r, i) => (
        <circle
          key={r.at}
          cx={x(i)}
          cy={y(r.score)}
          r="5.5"
          fill="var(--color-solar)"
          stroke="var(--color-void)"
          strokeWidth="2.5"
          className="origin-center transition-transform duration-500 [transform-box:fill-box] hover:scale-150"
          style={{ transform: visible ? undefined : "scale(0)", transitionDelay: `${300 + (i * 1200) / rows.length}ms` }}
        >
          <title>{`${r.score}, ${shortDate(r.at)}`}</title>
        </circle>
      ))}
    </svg>
  );
}

function Totals({ data }: { data: Progress }) {
  const best = Math.max(0, ...data.interviews.map((i) => i.score));
  const checked = data.skills.filter((s) => (s.assessed ?? 0) > 0).length;
  const totals = [
    { value: data.streak, suffix: "", text: data.streak === 1 ? "day in a row" : "days in a row", icon: Flame },
    { value: checked, suffix: "", text: checked === 1 ? "skill shown in a check" : "skills shown in a check", icon: BadgeCheck },
    { value: data.plan?.done ?? 0, suffix: "", text: "plan steps finished", icon: Route },
    { value: best, suffix: "", text: "best interview score", icon: Trophy },
  ];
  return (
    <dl className="mb-5 grid grid-cols-2 gap-4 lg:grid-cols-4">
      {totals.map((t) => (
        <Neon key={t.text} data-tilt className="overflow-hidden p-5">
          <t.icon className="text-violet absolute -right-3 -bottom-4 size-24 opacity-20" aria-hidden />
          <div className="flex flex-col-reverse">
            <dt className="text-muted mt-1">{t.text}</dt>
            <dd className="font-display text-5xl font-semibold">
              <CountUp value={t.value} suffix={t.suffix} />
            </dd>
          </div>
        </Neon>
      ))}
    </dl>
  );
}

const PROOF = { assessed: { tone: "good", label: "Checked" }, evidence: { tone: "violet", label: "Backed by work" }, claimed: { tone: "neutral", label: "Your own rating" } } as const;

function ProgressContent() {
  const { data, error, reload } = useData<Progress>("/progress");
  const { data: dashboard } = useData<Dashboard>("/dashboard");
  if (error && !data) return <ErrorState message={error.message} retry={reload} />;
  if (!data) return <Loading />;
  const goal = dashboard?.role?.title ?? "your goal";
  const active = data.activity.some((a) => a.count) || data.assessments.length || data.interviews.length;
  return (
    <>
      <PageHeader title="Progress" lead="What you have practised, what has been checked, and what is still your own rating." />
      {!active && (
        <div className="mb-5">
          <EmptyState icon={ChartNoAxesColumnIncreasing} title="Your first step will show here" action={<LinkButton href="/learn">Open my plan</LinkButton>}>
            Finish a lesson, take a check or practise an interview.
          </EmptyState>
        </div>
      )}
      {Boolean(active) && <Totals data={data} />}
      {data.skills.length > 0 && (
        <Panel className="mb-5 overflow-hidden !p-6 sm:!p-8">
          <h2 className="sr-only">Skill map</h2>
          <SkillOrbit skills={data.skills.map((s) => ({ skill: s.skill, name: s.name, level: s.assessed ?? s.claimed, level_name: s.level_name, status: s.status }))} goal={goal} />
        </Panel>
      )}
      <div className="grid gap-5 xl:grid-cols-2 xl:[&>*:last-child:nth-child(odd)]:col-span-2">
        {Boolean(active) && (
          <Panel>
            <h2 className="mb-4 text-xl font-semibold">Learning activity by week</h2>
            <Activity rows={data.activity} />
          </Panel>
        )}
        {data.plan && (
          <Panel>
            <h2 className="text-xl font-semibold">Learning plan</h2>
            <ProgressBar value={data.plan.progress} label="Plan progress" className="mt-4" />
            <p className="text-muted mt-2">
              {data.plan.done} of {data.plan.total} steps, {data.plan.progress} percent
            </p>
            <ol className="mt-4 space-y-2">
              {data.plan.phases.map((p) => (
                <li key={p.name} className="flex justify-between gap-3">
                  {p.name}
                  <Badge tone={p.status === "done" ? "good" : p.status === "current" ? "warn" : "neutral"}>{p.status === "done" ? "Done" : p.status === "current" ? "Now" : "Later"}</Badge>
                </li>
              ))}
            </ol>
          </Panel>
        )}
        {data.interviews.length > 0 && (
          <Panel>
            <h2 className="text-xl font-semibold">Interview practice</h2>
            <ScoreLine rows={data.interviews} />
            <ul className="divide-line/60 mt-2 divide-y">
              {[...data.interviews]
                .reverse()
                .slice(0, 6)
                .map((i) => (
                  <li key={i.id}>
                    <Link href={`/interviews/${i.id}/report`} className="flex justify-between gap-3 py-2.5 hover:underline">
                      <span>
                        {capital(i.mode)} <span className="text-muted text-sm">{shortDate(i.at)}</span>
                      </span>
                      <strong>{i.score}</strong>
                    </Link>
                  </li>
                ))}
            </ul>
          </Panel>
        )}
        {data.assessments.length > 0 && (
          <Panel>
            <h2 className="text-xl font-semibold">Knowledge checks</h2>
            {data.improvement.length > 0 && (
              <ul className="mt-3 space-y-1.5">
                {data.improvement.map((i) => (
                  <li key={i.skill}>
                    <strong className="font-medium">{i.name}</strong>: {i.first} to {i.latest} percent over {plural(i.attempts, "attempt")}
                  </li>
                ))}
              </ul>
            )}
            <ul className="divide-line/60 mt-2 divide-y">
              {[...data.assessments]
                .reverse()
                .slice(0, 8)
                .map((a) => (
                  <li key={a.at} className="flex justify-between gap-3 py-2.5">
                    <Link href={`/learn/${a.skill}`} className="hover:underline">
                      {a.name} <span className="text-muted text-sm">{shortDate(a.at)}</span>
                    </Link>
                    <strong>{a.score}%</strong>
                  </li>
                ))}
            </ul>
          </Panel>
        )}
        <Panel className="xl:col-span-2">
          <h2 className="text-xl font-semibold">Skills and how they are supported</h2>
          <ul className="mt-3 grid gap-x-8 sm:grid-cols-2">
            {data.skills.map((s) => (
              <li key={s.skill} className="border-line/50 flex items-center justify-between gap-3 border-b py-2.5">
                <Link href={`/learn/${s.skill}`} className="hover:underline">
                  {s.name} <span className="text-muted text-sm">{s.level_name === "None" ? "Not yet confirmed" : s.level_name}</span>
                </Link>
                <Badge tone={PROOF[s.status].tone}>{PROOF[s.status].label}</Badge>
              </li>
            ))}
          </ul>
        </Panel>
      </div>
      <p className="text-muted mt-6 text-sm">{data.note}</p>
    </>
  );
}

export default function ProgressPage() {
  return (
    <Private>
      <ProgressContent />
    </Private>
  );
}
