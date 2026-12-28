"use client";

import { Hammer } from "lucide-react";
import Link from "next/link";
import { Badge, Disclosure, ErrorState, LinkButton, Loading, PageHeader, Panel, Ring } from "@/components/ui/basics";
import { EffortTable } from "@/features/effort";
import { SkillImpactPanel } from "@/features/what-if";
import { plural } from "@/lib/format";
import type { FullGapReport, GapRow } from "@/lib/types";
import { useData } from "@/lib/use-data";

function Rows({ rows, showLevel }: { rows: GapRow[]; showLevel?: boolean }) {
  return (
    <ul className="divide-line/60 divide-y">
      {rows.map((r) => (
        <li key={r.skill} className="py-3">
          <div className="flex items-baseline justify-between gap-3">
            <Link href={`/learn/${r.skill}`} className="font-medium hover:underline">
              {r.name}
            </Link>
            {showLevel && (
              <span className="text-muted shrink-0 text-sm">
                {r.level_name === "None" ? "New" : r.level_name}, needs {r.needed_name.toLowerCase()}
              </span>
            )}
          </div>
          <p className="text-muted mt-0.5 text-[15px]">{r.why}</p>
        </li>
      ))}
    </ul>
  );
}

export default function GapsPage() {
  const { data, error, reload } = useData<FullGapReport>("/skill-gaps");
  if (error && !data) return <ErrorState message={error.message} retry={reload} />;
  if (!data) return <Loading />;
  const first = [...data.missing, ...data.improve][0];
  return (
    <>
      <PageHeader
        title="Your skill gaps"
        lead={
          data.basis === "selected"
            ? `Compared with ${plural(data.jobs.length, "job you saved", "jobs you saved")}.`
            : data.jobs.length
              ? `Compared with your ${plural(data.jobs.length, "closest match", "closest matches")}. Save jobs to compare with the ones you want.`
              : "Compared with the usual foundation for your role, because no matching jobs were found yet."
        }
        action={first && <LinkButton href={`/learn/${first.skill}`}>Learn {first.name} first</LinkButton>}
      />
      <SkillImpactPanel />
      <div className="grid gap-5 xl:grid-cols-2">
        <Panel>
          <h2 className="text-xl font-semibold">To learn</h2>
          <p className="text-muted text-sm">Most useful first. Skills that several jobs share come at the top.</p>
          {data.missing.length ? <Rows rows={data.missing.slice(0, 10)} /> : <p className="mt-3">Nothing required is missing. Good position to be in.</p>}
        </Panel>
        <div className="space-y-5">
          <Panel>
            <div className="flex items-center gap-4">
              {data.coverage !== null && <Ring value={data.coverage} size={72} label="Needed skills covered" />}
              <div>
                <h2 className="text-xl font-semibold">Covered</h2>
                <p className="text-muted text-sm">{plural(data.covered.length, "skill")} at the level these jobs need.</p>
              </div>
            </div>
            <ul className="mt-3 flex flex-wrap gap-2">
              {data.covered.map((r) => (
                <li key={r.skill}>
                  <Badge tone={r.verified ? "good" : "neutral"}>
                    {r.name}
                    {r.verified && ", checked"}
                  </Badge>
                </li>
              ))}
            </ul>
          </Panel>
          {data.improve.length > 0 && (
            <Panel>
              <h2 className="text-xl font-semibold">To strengthen</h2>
              <Rows rows={data.improve} showLevel />
            </Panel>
          )}
        </div>
      </div>
      <div className="mt-5 space-y-3">
        <Disclosure title="Estimated preparation effort" hint={`${data.effort.low}-${data.effort.high} hours`}>
          <EffortTable effort={data.effort} />
        </Disclosure>
        {data.transferable.length > 0 && (
          <Disclosure title="Skills that carry over" hint={plural(data.transferable.length, "head start")}>
            <ul className="space-y-2">
              {data.transferable.map((t) => (
                <li key={t.name}>
                  <strong className="font-medium">{t.name}.</strong> {t.note}
                </li>
              ))}
            </ul>
          </Disclosure>
        )}
        {data.prerequisites.length > 0 && (
          <Disclosure title="Foundations to cover first" hint={plural(data.prerequisites.length, "topic")}>
            <ul className="space-y-2">
              {data.prerequisites.map((p) => (
                <li key={p.skill}>
                  <Link href={`/learn/${p.skill}`} className="font-medium hover:underline">
                    {p.name}
                  </Link>{" "}
                  <span className="text-muted">before {p.needed_for}</span>
                </li>
              ))}
            </ul>
          </Disclosure>
        )}
        {data.practical.length > 0 && (
          <Disclosure title="Skills without proof" hint={plural(data.practical.length, "skill")}>
            <p>These jobs ask for skills you list, but no project or repository on your profile shows them yet: {data.practical.map((p) => p.name).join(", ")}.</p>
          </Disclosure>
        )}
        {data.optional.length > 0 && (
          <Disclosure title="Optional skills" hint="Helpful, not required">
            <Rows rows={data.optional} />
          </Disclosure>
        )}
      </div>
      {data.projects.length > 0 && (
        <section className="mt-10">
          <h2 className="text-2xl font-semibold">Projects that would prove it</h2>
          <p className="text-muted mt-1 mb-4">Chosen because they close your gaps. One finished project is worth more than three started ones.</p>
          <div className="space-y-3">
            {data.projects.map((p, i) => (
              <Disclosure
                key={p.key}
                open={i === 0}
                title={
                  <span className="flex items-center gap-3">
                    <Hammer className="text-molten size-5" aria-hidden /> {p.title}
                  </span>
                }
                hint={`${p.level}, ${p.hours[0]}-${p.hours[1]} hours`}
              >
                <p className="text-lg">{p.objective}</p>
                <p className="mt-3 flex flex-wrap gap-2">
                  {p.closes.map((s) => (
                    <Badge key={s} tone="bad">
                      Closes: {s}
                    </Badge>
                  ))}
                  {p.proves.map((s) => (
                    <Badge key={s} tone="good">
                      Proves: {s}
                    </Badge>
                  ))}
                </p>
                <div className="mt-4 grid gap-5 sm:grid-cols-2">
                  {(
                    [
                      ["You will learn to", p.outcomes],
                      ["Core features", p.features],
                      ["How to show it", p.proof],
                    ] as const
                  ).map(([name, items]) => (
                    <div key={name}>
                      <h3 className="font-semibold">{name}</h3>
                      <ul className="marker:text-violet mt-1 list-disc space-y-1 pl-5">
                        {items.map((x) => (
                          <li key={x}>{x}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                  <div>
                    <h3 className="font-semibold">Suggested shape</h3>
                    <p className="mt-1">{p.architecture}</p>
                    <p className="text-muted mt-2 text-sm">Possible stack: {p.stack.join(", ")}</p>
                  </div>
                </div>
              </Disclosure>
            ))}
          </div>
        </section>
      )}
    </>
  );
}
