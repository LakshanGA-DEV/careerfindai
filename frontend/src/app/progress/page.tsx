"use client";

import { ChartNoAxesColumnIncreasing, Flame } from "lucide-react";
import Link from "next/link";
import { Badge, EmptyState, ErrorState, LinkButton, Loading, PageHeader, Panel, ProgressBar } from "@/components/ui/basics";
import { Private } from "@/features/private";
import { capital, plural, shortDate } from "@/lib/format";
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
  const most = Math.max(4, ...rows.map((r) => r.count));
  return (
    <figure>
      <div className="flex h-44 items-end gap-2" aria-hidden>
        {rows.map((r) => (
          <div key={r.week} className="flex h-full flex-1 flex-col justify-end gap-1.5 text-center">
            <span className="text-sm font-semibold">{r.count || ""}</span>
            <div className="from-infrared to-solar mx-auto w-full max-w-12 rounded-t-md bg-linear-to-t" style={{ height: `${Math.max(2, (100 * r.count) / most)}%`, opacity: r.count ? 1 : 0.25 }} />
            <span className="text-muted text-xs whitespace-nowrap">{weekLabel(r.week)}</span>
          </div>
        ))}
      </div>
      <figcaption className="sr-only">Learning activities per week: {rows.map((r) => `${weekLabel(r.week)}: ${r.count}`).join(", ")}</figcaption>
    </figure>
  );
}

/** Scores over time. The line needs at least two points; the exact numbers are listed below it. */
function ScoreLine({ rows }: { rows: { score: number; at: string }[] }) {
  if (rows.length < 2) return null;
  const x = (i: number) => 24 + (i * 552) / (rows.length - 1);
  const y = (score: number) => 130 - score * 1.15;
  return (
    <svg viewBox="0 0 600 150" className="mt-3 w-full" role="img" aria-label={`Scores over time: ${rows.map((r) => r.score).join(", ")}`}>
      {[0, 50, 100].map((v) => (
        <g key={v}>
          <line x1="24" x2="576" y1={y(v)} y2={y(v)} stroke="var(--color-line)" strokeDasharray={v ? "3 5" : undefined} />
          <text x="0" y={y(v) + 4} fill="var(--color-muted)" fontSize="11">
            {v}
          </text>
        </g>
      ))}
      <polyline points={rows.map((r, i) => `${x(i)},${y(r.score)}`).join(" ")} fill="none" stroke="var(--color-molten)" strokeWidth="2.5" strokeLinejoin="round" />
      {rows.map((r, i) => (
        <circle key={r.at} cx={x(i)} cy={y(r.score)} r="4.5" fill="var(--color-solar)" stroke="var(--color-void)" strokeWidth="2">
          <title>{`${r.score}, ${shortDate(r.at)}`}</title>
        </circle>
      ))}
    </svg>
  );
}

const PROOF = { assessed: { tone: "good", label: "Checked" }, evidence: { tone: "violet", label: "Backed by work" }, claimed: { tone: "neutral", label: "Your own rating" } } as const;

function ProgressContent() {
  const { data, error, reload } = useData<Progress>("/progress");
  if (error && !data) return <ErrorState message={error.message} retry={reload} />;
  if (!data) return <Loading />;
  const active = data.activity.some((a) => a.count) || data.assessments.length || data.interviews.length;
  return (
    <>
      <PageHeader
        title="Progress"
        lead="What you have practised, what has been checked, and what is still your own rating."
        action={
          data.streak > 0 && (
            <Badge tone="solar" className="px-4 py-1.5 text-sm">
              <Flame className="size-4" aria-hidden /> {data.streak}-day streak
            </Badge>
          )
        }
      />
      {!active && (
        <div className="mb-5">
          <EmptyState icon={ChartNoAxesColumnIncreasing} title="Your first step will show here" action={<LinkButton href="/learn">Open my plan</LinkButton>}>
            Finish a lesson, take a check or practise an interview.
          </EmptyState>
        </div>
      )}
      <div className="grid gap-5 xl:grid-cols-2">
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
