"use client";

import { CircleCheck, CirclePlus } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Button, Disclosure, ErrorState, LinkButton, Loading, Neon, PageHeader, Panel, ProgressBar, Ring } from "@/components/ui/basics";
import { Field, Select } from "@/components/ui/form";
import { Documents } from "@/features/documents";
import { Private } from "@/features/private";
import { api, errorText } from "@/lib/api";
import { shortDate } from "@/lib/format";
import type { DocumentRecord, JobCard, Profile } from "@/lib/types";
import { refresh, useData } from "@/lib/use-data";

interface Item {
  name: string;
  ok?: boolean;
  found?: boolean;
  tip?: string;
}
interface Report {
  score: number;
  parts: { name: string; weight: number; score: number | null }[];
  required: Item[];
  preferred: Item[];
  keywords: { word: string; found: boolean }[];
  sections: Item[];
  formatting: Item[];
  suggestions: { kind: string; text: string; tip: string }[];
  method: string[];
}

function CheckList({ title, items }: { title: string; items: Item[] }) {
  if (!items.length) return null;
  return (
    <div>
      <h3 className="font-semibold">{title}</h3>
      <ul className="mt-2 space-y-1.5">
        {items.map((i) => {
          const good = i.ok ?? i.found;
          return (
            <li key={i.name} className="flex gap-2.5">
              {good ? <CircleCheck className="text-solar mt-0.5 size-5 shrink-0" aria-label="Found" /> : <CirclePlus className="text-coral mt-0.5 size-5 shrink-0" aria-label="Missing" />}
              <span>
                {i.name}
                {!good && i.tip && <span className="text-muted block text-sm">{i.tip}</span>}
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

function ReportView({ report, job }: { report: Report; job: JobCard }) {
  return (
    <div className="space-y-5">
      <Neon className="grid items-center gap-6 p-6 sm:grid-cols-[auto_1fr]">
        <Ring value={report.score} size={110} label="Resume compared with this job" />
        <div>
          <h2 className="text-2xl font-semibold">Compared with {job.title}</h2>
          <ul className="mt-3 space-y-2.5">
            {report.parts.map((p) => (
              <li key={p.name}>
                <div className="mb-1 flex justify-between text-sm">
                  <span>{p.name}</span>
                  <span className="text-muted">{p.score === null ? "Not in this listing" : `${p.score}, weight ${p.weight}`}</span>
                </div>
                {p.score !== null && <ProgressBar value={p.score} label={p.name} />}
              </li>
            ))}
          </ul>
        </div>
      </Neon>
      {report.suggestions.length > 0 && (
        <Panel>
          <h2 className="text-xl font-semibold">Suggestions</h2>
          <p className="text-muted text-sm">You make the changes yourself. Your file is never edited.</p>
          <ul className="divide-line/60 mt-2 divide-y">
            {report.suggestions.map((s) => (
              <li key={s.text} className="py-3">
                <p className="text-molten text-sm font-semibold">{s.kind}</p>
                <p>{s.text}</p>
                <p className="text-muted text-[15px]">{s.tip}</p>
              </li>
            ))}
          </ul>
        </Panel>
      )}
      <Panel className="grid gap-6 sm:grid-cols-2">
        <CheckList title="Required skills" items={report.required} />
        <CheckList title="Preferred skills" items={report.preferred} />
        <CheckList title="Sections" items={report.sections} />
        <CheckList title="Formatting" items={report.formatting} />
        <CheckList title="Words this listing repeats" items={report.keywords.map((k) => ({ name: k.word, found: k.found }))} />
      </Panel>
      <Disclosure title="How this is calculated">
        <ul className="marker:text-violet list-disc space-y-1.5 pl-5">
          {report.method.map((m) => (
            <li key={m}>{m}</li>
          ))}
        </ul>
      </Disclosure>
    </div>
  );
}

function ResumeContent() {
  const params = useSearchParams();
  const { data: profile, error: profileError, reload } = useData<Profile>("/profile");
  const { data: documents } = useData<DocumentRecord[]>("/profile/documents");
  const { data: saved } = useData<{ job: JobCard }[]>("/saved");
  const linked = params.get("job");
  const { data: linkedJob } = useData<JobCard>(linked ? `/jobs/${linked}` : null);
  const { data: past } = useData<{ id: string; score: number; at: string; job: { id: string; title: string; company: string } }[]>("/resume-lab");
  const [document, setDocument] = useState("");
  const [job, setJob] = useState("");
  const [result, setResult] = useState<{ job: JobCard; report: Report } | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  if (profileError && !profile) return <ErrorState message={profileError.message} retry={reload} />;
  if (!profile || !documents || !saved) return <Loading />;
  const jobs = [...(linkedJob ? [linkedJob] : []), ...saved.map((s) => s.job).filter((j) => j.id !== linked)];
  const documentId = document || documents[0]?.id || "";
  const jobId = job || jobs[0]?.id || "";
  const compare = async () => {
    setBusy(true);
    setError("");
    try {
      setResult(await api("/resume-lab", { body: { document_id: documentId, job_id: jobId } }));
      void refresh("/resume-lab");
    } catch (e) {
      setError(errorText(e));
    }
    setBusy(false);
  };
  return (
    <>
      <PageHeader title="Resume Lab" lead="Compare your resume with a real job and see what to make clearer." />
      {documents.length === 0 ? (
        <Documents profile={profile} />
      ) : (
        <div className="space-y-5">
          <Panel>
            {jobs.length ? (
              <form
                className="grid items-end gap-4 md:grid-cols-[1fr_1.4fr_auto]"
                onSubmit={(e) => {
                  e.preventDefault();
                  void compare();
                }}
              >
                <Field label="Resume">
                  {(ids) => (
                    <Select {...ids} value={documentId} onChange={(e) => setDocument(e.target.value)}>
                      {documents.map((d) => (
                        <option key={d.id} value={d.id}>
                          {d.filename}
                        </option>
                      ))}
                    </Select>
                  )}
                </Field>
                <Field label="Job">
                  {(ids) => (
                    <Select {...ids} value={jobId} onChange={(e) => setJob(e.target.value)}>
                      {jobs.map((j) => (
                        <option key={j.id} value={j.id}>
                          {j.title}, {j.company.name}
                        </option>
                      ))}
                    </Select>
                  )}
                </Field>
                <Button type="submit" busy={busy}>
                  Compare
                </Button>
              </form>
            ) : (
              <div className="flex flex-wrap items-center justify-between gap-4">
                <p>Save a job first, so there is something to compare your resume with.</p>
                <LinkButton href="/match">Find jobs</LinkButton>
              </div>
            )}
            {error && (
              <p role="alert" className="mt-3 text-[#ff8fa3]">
                {error}
              </p>
            )}
          </Panel>
          {result && <ReportView report={result.report} job={result.job} />}
          {past && past.length > 0 && (
            <Disclosure title="Earlier comparisons">
              <ul className="divide-line/60 divide-y">
                {past.map((p) => (
                  <li key={p.id} className="flex justify-between gap-3 py-2.5">
                    <Link href={`/jobs/${p.job.id}`} className="hover:underline">
                      {p.job.title}, {p.job.company} <span className="text-muted text-sm">{shortDate(p.at)}</span>
                    </Link>
                    <strong>{p.score}</strong>
                  </li>
                ))}
              </ul>
            </Disclosure>
          )}
          <Documents profile={profile} />
        </div>
      )}
    </>
  );
}

export default function ResumePage() {
  return (
    <Private>
      <Suspense fallback={<Loading />}>
        <ResumeContent />
      </Suspense>
    </Private>
  );
}
