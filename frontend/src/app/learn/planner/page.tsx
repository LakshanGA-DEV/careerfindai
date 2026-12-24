"use client";

import clsx from "clsx";
import { CalendarDays, Check, ChevronLeft, ChevronRight, CalendarPlus, RotateCcw } from "lucide-react";
import { motion } from "motion/react";
import Link from "next/link";
import { useState } from "react";
import { sparks } from "@/components/motion/sparks";
import { Badge, Button, buttonClass, Disclosure, EmptyState, ErrorState, LinkButton, Loading, Neon, PageHeader } from "@/components/ui/basics";
import { useToast } from "@/components/ui/overlay";
import { api, errorText } from "@/lib/api";
import { minutesText, plural } from "@/lib/format";
import { refresh, useData } from "@/lib/use-data";

interface Task {
  id: string;
  day: string;
  kind: string;
  title: string;
  minutes: number;
  skill: string;
  status: "planned" | "done" | "skipped";
  moved: boolean;
}
interface Planner {
  today: string;
  start: string;
  tasks: Task[];
  missed: number;
  has_plan: boolean;
  minutes_per_day: number;
  study_days: number[];
  hours_per_week: number;
  preferred_time: string;
  target_note: string;
  milestones: { name: string; status: string; modules: string[] }[];
}

const addDays = (iso: string, days: number) => {
  const date = new Date(`${iso}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
};
const dayName = (iso: string, options: Intl.DateTimeFormatOptions) => new Date(`${iso}T00:00:00Z`).toLocaleDateString("en", { timeZone: "UTC", ...options });
const linkFor = (task: Task) => (task.skill ? `/learn/${task.skill}` : task.kind === "interview" ? "/interviews" : "/learn");

export default function PlannerPage() {
  const [start, setStart] = useState("");
  const path = `/planner${start ? `?start=${start}` : ""}`;
  const { data, error, reload } = useData<Planner>(path);
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  if (error && !data) return <ErrorState message={error.message} retry={reload} />;
  if (!data) return <Loading />;
  if (!data.has_plan)
    return (
      <EmptyState icon={CalendarDays} title="Your week starts with a plan" action={<LinkButton href="/learn">Create my learning plan</LinkButton>}>
        The planner then fills the days you can study, without asking for more time than you have.
      </EmptyState>
    );
  const update = async (task: Task, body: { status?: string; day?: string }) => {
    try {
      await api(`/planner/${task.id}`, { method: "PATCH", body });
      await refresh("/planner", "/dashboard");
    } catch (e) {
      toast(errorText(e), "bad");
    }
  };
  const rebuild = async () => {
    setBusy(true);
    try {
      const { scheduled } = await api<{ scheduled: number }>("/planner/rebuild", { method: "POST" });
      await refresh("/planner", "/dashboard");
      toast(`${plural(scheduled, "session")} planned from today. Finished work stayed in place.`);
    } catch (e) {
      toast(errorText(e), "bad");
    }
    setBusy(false);
  };
  const days = Array.from({ length: 7 }, (_, i) => addDays(data.start, i));
  return (
    <>
      <PageHeader
        title="Weekly planner"
        lead={
          <>
            {data.hours_per_week} hours a week, {minutesText(data.minutes_per_day)} on each study day, in the {data.preferred_time}.{" "}
            <Link href="/settings#study" className="text-solar underline decoration-solar/45 underline-offset-3 transition hover:decoration-solar">
              Change my times
            </Link>
          </>
        }
        action={
          <>
            <a href="/api/v1/planner/calendar.ics" download="careerforge-study-plan.ics" className={buttonClass("quiet")}>
              <CalendarPlus className="size-4.5" aria-hidden /> Add to my calendar
            </a>
            <Button look="outline" busy={busy} onClick={rebuild}>
              {!busy && <RotateCcw className="size-4" aria-hidden />} Replan from today
            </Button>
          </>
        }
      />
      {data.missed > 0 && (
        <Neon tone="coral" className="mb-5 flex flex-wrap items-center gap-4 p-5">
          <p className="min-w-56 flex-1">
            <strong className="font-semibold">{plural(data.missed, "session")} went by.</strong> That happens. Move them into the coming days with one press.
          </p>
          <Button size="sm" busy={busy} onClick={rebuild}>
            Move them forward
          </Button>
        </Neon>
      )}
      {data.target_note && <p className="border-line bg-raised mb-5 rounded-2xl border px-4 py-3">{data.target_note}</p>}
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-xl font-semibold">
          {dayName(data.start, { day: "numeric", month: "long" })} to {dayName(addDays(data.start, 6), { day: "numeric", month: "long" })}
        </h2>
        <div className="flex gap-1">
          <Button look="quiet" size="sm" aria-label="Previous week" onClick={() => setStart(addDays(data.start, -7))}>
            <ChevronLeft className="size-5" aria-hidden />
          </Button>
          <Button look="quiet" size="sm" onClick={() => setStart("")}>
            This week
          </Button>
          <Button look="quiet" size="sm" aria-label="Next week" onClick={() => setStart(addDays(data.start, 7))}>
            <ChevronRight className="size-5" aria-hidden />
          </Button>
        </div>
      </div>
      <motion.ol key={data.start} data-still initial={{ opacity: 0, x: 40 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }} className="space-y-3">
        {days.map((day) => {
          const tasks = data.tasks.filter((t) => t.day === day);
          const isToday = day === data.today;
          return (
            <li key={day} className={clsx("panel grid gap-x-5 gap-y-2 p-4 sm:grid-cols-[8.5rem_1fr] sm:p-5", isToday && "!border-solar/70 shadow-[0_0_40px_-16px_var(--color-molten)]")}>
              <h3 className="text-lg font-semibold">
                {dayName(day, { weekday: "long" })}
                <span className="text-muted block font-sans text-sm font-normal">{isToday ? "Today" : dayName(day, { day: "numeric", month: "short" })}</span>
              </h3>
              {tasks.length ? (
                <ul className="divide-line/50 divide-y">
                  {tasks.map((task) => (
                    <li key={task.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-1.5">
                      <button
                        type="button"
                        aria-pressed={task.status === "done"}
                        aria-label={`${task.title}: ${task.status === "done" ? "done" : "mark as done"}`}
                        onClick={(e) => {
                          if (task.status !== "done") sparks(e.currentTarget);
                          void update(task, { status: task.status === "done" ? "planned" : "done" });
                        }}
                        className="press grid size-11 shrink-0 place-items-center"
                      >
                        <span className={clsx("grid size-6.5 place-items-center rounded-full border-2 transition duration-300 hover:scale-110", task.status === "done" ? "border-solar bg-solar text-void" : "border-violet/70")}>
                          {task.status === "done" && <Check className="pop size-4" aria-hidden />}
                        </span>
                      </button>
                      <Link href={linkFor(task)} className={clsx("min-w-0 flex-1 hover:underline", task.status !== "planned" && "text-muted", task.status === "skipped" && "line-through")}>
                        {task.title}
                      </Link>
                      {task.moved && <Badge>Moved</Badge>}
                      <span className="text-muted text-sm">{minutesText(task.minutes)}</span>
                      {task.status === "planned" && day >= data.today && (
                        <Button look="quiet" size="sm" onClick={() => update(task, { day: addDays(day, 1) })}>
                          {day === data.today ? "Tomorrow" : "Next day"}
                        </Button>
                      )}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-muted self-center">{day < data.today ? "Nothing recorded" : "Free day"}</p>
              )}
            </li>
          );
        })}
      </motion.ol>
      <div className="mt-6">
        <Disclosure title="Milestones">
          <ol className="space-y-3">
            {data.milestones.map((m) => (
              <li key={m.name} className="flex gap-3">
                <Badge tone={m.status === "done" ? "good" : m.status === "current" ? "warn" : "neutral"} className="h-6">
                  {m.status === "done" ? "Done" : m.status === "current" ? "Now" : "Later"}
                </Badge>
                <span>
                  <strong className="font-medium">{m.name}.</strong> <span className="text-muted">{m.modules.join(", ")}</span>
                </span>
              </li>
            ))}
          </ol>
        </Disclosure>
      </div>
    </>
  );
}
