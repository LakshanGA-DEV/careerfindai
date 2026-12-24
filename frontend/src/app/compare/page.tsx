"use client";

import { Scale } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { Badge, Button, EmptyState, ErrorState, LinkButton, Loading, PageHeader, Panel, Ring } from "@/components/ui/basics";
import { Check } from "@/components/ui/form";
import { ReadinessBadge } from "@/features/jobs";
import { Private } from "@/features/private";
import { api, errorText } from "@/lib/api";
import { capital, experienceText, placeText, salaryText } from "@/lib/format";
import type { JobCard, MatchBrief } from "@/lib/types";
import { useData } from "@/lib/use-data";

interface Comparison {
  columns: { job: JobCard; match: MatchBrief; experience: { summary: string }; effort: { low: number; high: number; weeks_low: number | null; weeks_high: number | null }; sponsorship: string | null }[];
  skills: { skill: string; name: string; group: "common" | "shared" | "specific" | "optional"; cells: Record<string, { kind: "required" | "preferred"; alternative: boolean; status: string | null }> }[];
}

const GROUPS = {
  common: ["In every job", "Learn these first. They help everywhere."],
  shared: ["In several jobs", "Good value for your time."],
  specific: ["Needed by one job", "Learn these if that job is your favourite."],
  optional: ["Optional", "They help, but no job here requires them."],
} as const;

function Picker({ selected }: { selected: string[] }) {
  const router = useRouter();
  const { data, error, reload } = useData<{ job: JobCard; match: MatchBrief | null }[]>("/saved");
  const [chosen, setChosen] = useState(selected);
  if (error && !data) return <ErrorState message={error.message} retry={reload} />;
  if (!data) return <Loading />;
  if (data.length < 2)
    return (
      <EmptyState icon={Scale} title="Save at least two jobs to compare" action={<LinkButton href="/match">Find jobs</LinkButton>}>
        The comparison shows which skills the jobs share, so you know what to learn first.
      </EmptyState>
    );
  return (
    <Panel>
      <h2 className="text-xl font-semibold">Choose two to four saved jobs</h2>
      <ul className="mt-3">
        {data.map(({ job }) => (
          <li key={job.id}>
            <Check
              checked={chosen.includes(job.id)}
              disabled={!chosen.includes(job.id) && chosen.length >= 4}
              onChange={(e) => setChosen(e.target.checked ? [...chosen, job.id] : chosen.filter((i) => i !== job.id))}
              label={
                <>
                  {job.title} <span className="text-muted">at {job.company.name}</span>
                </>
              }
            />
          </li>
        ))}
      </ul>
      <Button className="mt-4" disabled={chosen.length < 2} onClick={() => router.push(`/compare?jobs=${chosen.join(",")}`)}>
        Compare {chosen.length > 1 ? chosen.length : ""} jobs
      </Button>
    </Panel>
  );
}

function Table({ ids }: { ids: string[] }) {
  const key = ids.join(",");
  const [result, setResult] = useState<{ key: string; data?: Comparison; error?: string }>({ key: "" });
  useEffect(() => {
    let current = true;
    api<Comparison>("/jobs/compare", { body: { jobs: key.split(",") } })
      .then((data) => current && setResult({ key, data }))
      .catch((error: unknown) => current && setResult({ key, error: errorText(error) }));
    return () => {
      current = false;
    };
  }, [key]);
  if (result.key !== key) return <Loading />;
  if (!result.data) return <ErrorState message={result.error ?? ""} />;
  const { columns, skills } = result.data;
  const facts: [string, (c: Comparison["columns"][number]) => React.ReactNode][] = [
    ["Compatibility", (c) => <Ring value={c.match.score} size={54} label="Profile compatibility" />],
    ["Readiness", (c) => <ReadinessBadge readiness={c.match.readiness} />],
    ["Experience", (c) => experienceText(c.job)],
    ["Location", (c) => `${placeText(c.job)}${c.job.arrangement === "unspecified" ? "" : `, ${c.job.arrangement}`}`],
    ["Pay", (c) => (c.job.salary ? salaryText(c.job.salary) : <span className="text-muted">Not stated</span>)],
    ["Preparation", (c) => `${c.effort.low}-${c.effort.high} hours`],
  ];
  return (
    <div className="space-y-6">
      <div className="panel overflow-x-auto" tabIndex={0} role="region" aria-label="Comparison table, scrolls sideways">
        <table className="w-full min-w-[40rem] text-left text-[15px]">
          <thead>
            <tr className="border-line border-b align-bottom">
              <td className="p-4" />
              {columns.map((c) => (
                <th key={c.job.id} scope="col" className="min-w-44 p-4 font-semibold">
                  <Link href={`/jobs/${c.job.id}`} className="font-display text-base hover:underline">
                    {c.job.title}
                  </Link>
                  <span className="text-muted block font-sans text-sm font-normal">{c.job.company.name}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {facts.map(([name, render]) => (
              <tr key={name} className="border-line/50 border-b last:border-0">
                <th scope="row" className="text-muted p-4 font-medium">
                  {name}
                </th>
                {columns.map((c) => (
                  <td key={c.job.id} className="p-4">
                    {render(c)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {(Object.keys(GROUPS) as (keyof typeof GROUPS)[]).map((group) => {
        const rows = skills.filter((s) => s.group === group);
        if (!rows.length) return null;
        return (
          <section key={group}>
            <h2 className="text-xl font-semibold">{GROUPS[group][0]}</h2>
            <p className="text-muted mb-3">{GROUPS[group][1]}</p>
            <div className="panel overflow-x-auto" tabIndex={0} role="region" aria-label={`${GROUPS[group][0]}, scrolls sideways`}>
              <table className="w-full min-w-[40rem] text-left text-[15px]">
                <thead className="sr-only">
                  <tr>
                    <th scope="col">Skill</th>
                    {columns.map((c) => (
                      <th key={c.job.id} scope="col">
                        {c.job.company.name}, {c.job.title}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row) => (
                    <tr key={row.skill} className="border-line/50 border-b last:border-0">
                      <th scope="row" className="w-1/4 p-3.5 font-medium">
                        <Link href={`/learn/${row.skill}`} className="hover:underline">
                          {row.name}
                        </Link>
                      </th>
                      {columns.map((c) => {
                        const cell = row.cells[c.job.id];
                        return (
                          <td key={c.job.id} className="min-w-44 p-3.5">
                            {cell ? (
                              <Badge tone={cell.kind === "required" ? "warn" : "neutral"}>
                                {capital(cell.kind)}
                                {cell.alternative ? ", one of several" : ""}
                              </Badge>
                            ) : (
                              <span className="text-muted">Not listed</span>
                            )}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        );
      })}
      <p className="text-muted text-sm">Read from the job descriptions. No employer is better for everyone, so weigh what matters to you.</p>
    </div>
  );
}

function CompareContent() {
  const ids = (useSearchParams().get("jobs") ?? "").split(",").filter(Boolean);
  return (
    <>
      <PageHeader
        title="Compare jobs"
        lead="See what your options share and where they differ."
        action={
          ids.length > 1 && (
            <LinkButton look="outline" href="/compare">
              Choose other jobs
            </LinkButton>
          )
        }
      />
      {ids.length > 1 ? <Table ids={ids} /> : <Picker selected={ids} />}
    </>
  );
}

export default function ComparePage() {
  return (
    <Private>
      <Suspense fallback={<Loading />}>
        <CompareContent />
      </Suspense>
    </Private>
  );
}
