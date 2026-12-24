"use client";

import clsx from "clsx";
import { ArrowRight, CircleCheck, CirclePlay, GraduationCap, RotateCcw } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Badge, Button, EmptyState, ErrorState, LinkButton, Loading, Neon, PageHeader, Panel, ProgressBar, type BadgeTone } from "@/components/ui/basics";
import { useToast } from "@/components/ui/overlay";
import { api, errorText } from "@/lib/api";
import { minutesText, plural } from "@/lib/format";
import type { Catalog, Plan, PlanModule } from "@/lib/types";
import { refresh, setData, useData } from "@/lib/use-data";

const STATUS: Record<PlanModule["status"], { label: string; tone: BadgeTone }> = {
  mastered: { label: "Mastered", tone: "good" },
  completed: { label: "Completed", tone: "good" },
  needs_revision: { label: "Needs revision", tone: "bad" },
  in_progress: { label: "In progress", tone: "warn" },
  not_started: { label: "Not started", tone: "neutral" },
};

function useCreatePlan() {
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const create = async (current?: Plan) => {
    setBusy(true);
    try {
      const plan = await api<Plan>("/curriculum", { method: "POST" });
      setData("/curriculum", plan);
      void refresh("/dashboard", "/planner");
      toast(!current ? "Your plan is ready." : plan.version === current.version ? "Your plan already matches your current gaps." : "Plan updated. Your progress was kept.");
    } catch (error) {
      toast(errorText(error), "bad");
    }
    setBusy(false);
  };
  return { busy, create };
}

function Module({ module }: { module: PlanModule }) {
  const done = module.lessons.filter((l) => l.done).length;
  return (
    <li className="panel hover:border-violet/60 relative flex items-center gap-4 p-4 transition sm:p-5">
      {module.status === "mastered" || module.status === "completed" ? <CircleCheck className="text-solar size-9 shrink-0" aria-hidden /> : module.status === "needs_revision" ? <RotateCcw className="text-coral size-9 shrink-0" aria-hidden /> : <CirclePlay className="text-molten size-9 shrink-0" aria-hidden />}
      <div className="min-w-0 flex-1">
        <h3 className="text-lg font-semibold">
          <Link href={`/learn/${module.skill}`} className="after:absolute after:inset-0 after:rounded-2xl">
            {module.name}
          </Link>
        </h3>
        <p className="text-muted mt-0.5 text-[15px]">{module.why}</p>
        <div className="mt-2.5 flex flex-wrap items-center gap-2">
          <Badge tone={STATUS[module.status].tone}>{STATUS[module.status].label}</Badge>
          {module.track === "company" && <Badge tone="violet">For {module.companies[0]}</Badge>}
          <span className="text-muted text-sm">
            {done} of {module.lessons.length} steps, {Math.max(1, Math.round(module.hours_low))}-{Math.max(2, Math.round(module.hours_high))} hours
          </span>
        </div>
      </div>
    </li>
  );
}

function PlanPage({ plan }: { plan: Plan }) {
  const { data: catalog } = useData<Catalog>("/catalog");
  const { busy, create } = useCreatePlan();
  const [phase, setPhase] = useState(plan.current?.phase ?? plan.phases[0]?.number ?? 1);
  const [all, setAll] = useState(false);
  const role = catalog?.roles.find((r) => r.key === plan.role)?.title;
  const current = plan.current;
  const shown = all ? plan.phases : plan.phases.filter((p) => p.number === phase);
  return (
    <>
      <PageHeader
        title="Your personalised curriculum"
        lead={
          <>
            {role && `For ${role}. `}
            {plan.basis.kind === "selected" ? `Built from ${plural(plan.basis.jobs.length, "job you saved", "jobs you saved")}.` : plan.basis.jobs.length ? `Built from your ${plural(plan.basis.jobs.length, "closest match", "closest matches")}. Save jobs to make it more precise.` : "Built from the usual foundation for this role. Save jobs to make it precise."}
          </>
        }
        action={
          <Button look="outline" busy={busy} onClick={() => create(plan)}>
            Update plan
          </Button>
        }
      />
      <div className="mb-6 flex items-center gap-4">
        <ProgressBar value={plan.progress} label="Plan progress" className="flex-1" />
        <span className="font-semibold">{plan.progress}%</span>
        <span className="text-muted hidden text-sm sm:inline">
          {plan.lessons_done} of {plan.lessons_total} steps
        </span>
      </div>
      {current ? (
        <Neon tone="solar" className="mb-8 flex flex-wrap items-center gap-x-8 gap-y-4 p-6">
          <div className="min-w-60 flex-1">
            <p className="text-solar font-semibold">Up next</p>
            <h2 className="mt-1 text-2xl font-semibold">{current.lesson?.title ?? current.name}</h2>
            <p className="text-muted mt-1.5">
              {current.why} {current.lesson && `About ${minutesText(current.lesson.minutes)}.`}
            </p>
          </div>
          <LinkButton href={`/learn/${current.skill}`} size="lg">
            {plan.lessons_done ? "Continue" : "Start"} <ArrowRight className="size-5" aria-hidden />
          </LinkButton>
        </Neon>
      ) : (
        <Neon tone="solar" className="mb-8 p-6">
          <h2 className="text-2xl font-semibold">You finished this plan</h2>
          <p className="text-muted mt-1">Practise with a specific job, or save new jobs and update the plan.</p>
        </Neon>
      )}
      <div className="grid gap-6 lg:grid-cols-[15rem_1fr]">
        <nav aria-label="Phases">
          <ol className="relative flex gap-2 overflow-x-auto pb-2 lg:block lg:space-y-1 lg:pb-0">
            {plan.phases.map((p) => (
              <li key={p.number} className="shrink-0">
                <button
                  type="button"
                  aria-current={!all && phase === p.number ? "step" : undefined}
                  onClick={() => {
                    setPhase(p.number);
                    setAll(false);
                  }}
                  className={clsx("flex min-h-12 w-full items-center gap-3 rounded-2xl border px-3.5 text-left transition", !all && phase === p.number ? "border-solar/70 bg-solar/12" : "hover:bg-raised border-transparent")}
                >
                  <span className={clsx("grid size-7 shrink-0 place-items-center rounded-full border-2 text-xs font-bold", p.status === "done" ? "border-solar bg-solar text-void" : p.status === "current" ? "border-molten text-molten" : "border-line text-muted")}>{p.status === "done" ? <CircleCheck className="size-4" aria-label="Done" /> : plan.phases.indexOf(p) + 1}</span>
                  <span className="font-medium whitespace-nowrap">{p.name}</span>
                </button>
              </li>
            ))}
          </ol>
          <Button look="quiet" size="sm" className="mt-3" aria-pressed={all} onClick={() => setAll(!all)}>
            {all ? "Show one phase" : "See the complete roadmap"}
          </Button>
        </nav>
        <div className="space-y-8">
          {shown.map((p) => (
            <section key={p.number}>
              <h2 className="mb-3 text-2xl font-semibold">
                Phase {plan.phases.indexOf(p) + 1}: {p.name}
              </h2>
              <ul className="space-y-3">
                {p.modules.map((m) => (
                  <Module key={m.skill} module={m} />
                ))}
              </ul>
            </section>
          ))}
        </div>
      </div>
      <p className="text-muted mt-8 text-sm">
        Version {plan.version}. {plan.reason} The remaining estimate for the whole plan is {plan.hours_low}-{plan.hours_high} study hours, based on planning assumptions.
      </p>
    </>
  );
}

export default function LearnPage() {
  const { data: plan, error, reload } = useData<Plan | null>("/curriculum");
  const { busy, create } = useCreatePlan();
  if (error && plan === undefined) return <ErrorState message={error.message} retry={reload} />;
  if (plan === undefined) return <Loading />;
  if (plan) return <PlanPage key={plan.id} plan={plan} />;
  return (
    <EmptyState
      icon={GraduationCap}
      title="Build your learning plan"
      action={
        <>
          <Button size="lg" busy={busy} onClick={() => create()}>
            Create my plan
          </Button>
          <LinkButton look="outline" size="lg" href="/match">
            Save jobs first
          </LinkButton>
        </>
      }
    >
      <p>It compares your skills with the jobs you saved, or your closest matches, and puts what is missing in a sensible order.</p>
      <Panel className="mt-5 text-left text-sm">You can update it whenever your goals change. Finished work is always kept.</Panel>
    </EmptyState>
  );
}
