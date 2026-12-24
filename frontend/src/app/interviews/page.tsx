"use client";

import clsx from "clsx";
import { ArrowRight, CodeXml, MessagesSquare, Mic, Presentation, UsersRound, type LucideIcon } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import art from "../../../public/art/interviewer.webp";
import { Button, Disclosure, ErrorState, LinkButton, Loading, Neon, PageHeader, Panel } from "@/components/ui/basics";
import { Chips, Field, Select } from "@/components/ui/form";
import { Private } from "@/features/private";
import { api, errorText } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import type { Catalog, CompanyCard, InterviewHeader, InterviewView, JobCard } from "@/lib/types";
import { refresh, setData, useData } from "@/lib/use-data";

type Mode = InterviewHeader["mode"];
const MODES: { key: Mode; name: string; text: string; icon: LucideIcon; minutes: number }[] = [
  { key: "technical", name: "Technical", text: "Concepts from your target role or a specific job", icon: MessagesSquare, minutes: 20 },
  { key: "coding", name: "Coding", text: "Solve problems in Python and run real tests", icon: CodeXml, minutes: 40 },
  { key: "project", name: "Project discussion", text: "Explain and defend what you built", icon: Presentation, minutes: 20 },
  { key: "behavioural", name: "HR and behavioural", text: "Teamwork, conflict, deadlines and motivation", icon: UsersRound, minutes: 20 },
];
interface Setup {
  suggested: { mode: Mode; difficulty: number; duration: number; role: string; focus_skill: string; focus_name: string };
  active: InterviewHeader | null;
  review: "model" | "rubric";
}

function SetupForm({ setup, catalog }: { setup: Setup; catalog: Catalog }) {
  const params = useSearchParams();
  const router = useRouter();
  const jobId = params.get("job");
  const { data: job } = useData<JobCard>(jobId ? `/jobs/${jobId}` : null);
  const { data: companies } = useData<CompanyCard[]>("/companies?");
  const [mode, setMode] = useState<Mode>((MODES.find((m) => m.key === params.get("mode"))?.key ?? setup.suggested.mode) as Mode);
  const [role, setRole] = useState("");
  const [company, setCompany] = useState(params.get("company") ?? "");
  const [difficulty, setDifficulty] = useState(setup.suggested.difficulty);
  const [duration, setDuration] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const stage = params.get("mode") === mode ? (params.get("stage") ?? "") : "";
  const focus = params.get("focus") ?? (jobId ? "" : setup.suggested.focus_skill);
  const focusName = catalog.skills.find((s) => s.key === focus)?.name;
  const minutes = duration || (MODES.find((m) => m.key === mode)?.minutes ?? 20);
  const start = async () => {
    setBusy(true);
    setError("");
    try {
      const session = await api<InterviewView>("/interviews", { body: { mode, role, company, difficulty, duration: minutes, job_id: jobId, stage, focus_skill: mode === "technical" ? focus : "" } });
      setData(`/interviews/${session.id}`, session);
      void refresh("/interviews/setup", "/interviews", "/dashboard");
      router.push(`/interviews/${session.id}`);
    } catch (e) {
      setError(errorText(e));
      setBusy(false);
    }
  };
  return (
    <Neon tone="violet" className="overflow-hidden">
      <div className="grid lg:grid-cols-[1fr_20rem]">
        <div className="p-5 sm:p-7">
          <h2 className="text-2xl font-semibold">{job ? `Practise for ${job.title}` : company ? `Practise for ${companies?.find((c) => c.slug === company)?.name ?? "this company"}` : "Choose a practice interview"}</h2>
          <fieldset className="mt-5">
            <legend className="sr-only">Interview type</legend>
            <div className="grid gap-3 sm:grid-cols-2">
              {MODES.map((m) => (
                <label key={m.key} className={clsx("has-focus-visible:outline-solar flex cursor-pointer gap-3.5 rounded-2xl border p-4 transition has-focus-visible:outline-2", mode === m.key ? "border-solar bg-solar/10" : "border-line hover:border-violet/60")}>
                  <input type="radio" name="mode" className="sr-only" checked={mode === m.key} onChange={() => setMode(m.key)} />
                  <m.icon className={clsx("mt-0.5 size-6 shrink-0", mode === m.key ? "text-solar" : "text-violet")} aria-hidden />
                  <span>
                    <span className="block font-semibold">{m.name}</span>
                    <span className="text-muted block text-sm">{m.text}</span>
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
          {mode === "technical" && focusName && <p className="text-muted mt-4 text-[15px]">It starts with {focusName}{params.get("focus") ? "." : ", because your recent results show it needs practice."}</p>}
          <div className="mt-5">
            <Disclosure title="Options" hint={`${minutes} minutes`}>
              <div className="grid gap-4 sm:grid-cols-2">
                {!job && (
                  <Field label="Role">
                    {(ids) => (
                      <Select {...ids} value={role || setup.suggested.role} onChange={(e) => setRole(e.target.value)}>
                        {catalog.roles.map((r) => (
                          <option key={r.key} value={r.key}>
                            {r.title}
                          </option>
                        ))}
                      </Select>
                    )}
                  </Field>
                )}
                {!job && (
                  <Field label="Company (optional)">
                    {(ids) => (
                      <Select {...ids} value={company} onChange={(e) => setCompany(e.target.value)}>
                        <option value="">No specific company</option>
                        {companies?.map((c) => (
                          <option key={c.slug} value={c.slug}>
                            {c.name}
                          </option>
                        ))}
                      </Select>
                    )}
                  </Field>
                )}
                <div>
                  <p className="mb-1.5 text-sm font-medium">Difficulty</p>
                  <Chips label="Difficulty" value={[difficulty]} onChange={([v]) => setDifficulty(v ?? 1)} options={[{ value: 1, label: "Entry" }, { value: 2, label: "Mid" }, { value: 3, label: "Senior" }]} />
                </div>
                <div>
                  <p className="mb-1.5 text-sm font-medium">Length in minutes</p>
                  <Chips label="Length in minutes" value={[minutes]} onChange={([v]) => setDuration(v ?? 20)} options={[10, 20, 40, 60].map((v) => ({ value: v, label: String(v) }))} />
                </div>
              </div>
            </Disclosure>
          </div>
          {error && (
            <p role="alert" className="mt-4 text-[#ff8fa3]">
              {error} {mode === "project" && <Link href="/profile" className="text-solar underline">Open my profile</Link>}
            </p>
          )}
          <Button size="lg" busy={busy} className="mt-6" onClick={start}>
            Start interview <ArrowRight className="size-5" aria-hidden />
          </Button>
          <p className="text-muted mt-4 text-sm">
            Text only for now, because no speech service is connected. Feedback comes after the session{setup.review === "rubric" ? " from a fixed rubric" : ", with help from a language model"}. Questions are practice material, not ones an employer shared.
          </p>
        </div>
        <div className="relative hidden lg:block">
          <Image src={art} alt="" className="absolute inset-0 size-full object-cover object-[62%_0] [mask-image:linear-gradient(90deg,transparent,black_30%)]" />
        </div>
      </div>
    </Neon>
  );
}

function InterviewsContent() {
  const { data: setup, error, reload } = useData<Setup>("/interviews/setup");
  const { data: catalog } = useData<Catalog>("/catalog");
  const { data: history } = useData<InterviewHeader[]>("/interviews");
  if (error && !setup) return <ErrorState message={error.message} retry={reload} />;
  if (!setup || !catalog) return <Loading />;
  const finished = history?.filter((h) => h.status === "completed") ?? [];
  return (
    <>
      <PageHeader title="AI Mock Interviews" lead="Practise privately, get specific feedback, and let the result shape what you learn next." />
      {setup.active && (
        <Neon tone="solar" className="mb-6 flex flex-wrap items-center gap-4 p-5">
          <Mic className="text-solar size-7" aria-hidden />
          <p className="min-w-56 flex-1">
            <strong className="font-semibold">{setup.active.mode_name} interview in progress.</strong> Your answers are saved.
          </p>
          <LinkButton href={`/interviews/${setup.active.id}`}>Continue</LinkButton>
        </Neon>
      )}
      <SetupForm setup={setup} catalog={catalog} />
      <Panel className="mt-6">
        <h2 className="text-xl font-semibold">Past interviews</h2>
        {finished.length ? (
          <ul className="divide-line/60 mt-2 divide-y">
            {finished.map((h) => (
              <li key={h.id}>
                <Link href={`/interviews/${h.id}/report`} className="hover:bg-raised/60 -mx-2 flex items-center gap-4 rounded-xl px-2 py-3">
                  <span className="min-w-0 flex-1">
                    <span className="block font-medium">
                      {h.mode_name}, {h.job?.title ?? h.role}
                    </span>
                    <span className="text-muted text-sm">
                      {h.company && `${h.company.name}, `}
                      {timeAgo(h.finished_at)}
                    </span>
                  </span>
                  <span className="font-display text-xl font-semibold">{h.score}</span>
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-muted mt-2">Your reports are kept here, so you can see how you improve.</p>
        )}
      </Panel>
    </>
  );
}

export default function InterviewsPage() {
  return (
    <Private>
      <Suspense fallback={<Loading />}>
        <InterviewsContent />
      </Suspense>
    </Private>
  );
}
