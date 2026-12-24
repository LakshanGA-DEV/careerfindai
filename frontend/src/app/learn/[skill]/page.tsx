"use client";

import { ArrowLeft, BookOpen, Check, ExternalLink, FlaskConical, Hammer, ListChecks, RotateCcw, type LucideIcon } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useRef, useState, type ReactNode } from "react";
import { Planet } from "@/components/motion/planet";
import { sparks } from "@/components/motion/sparks";
import { Badge, Button, ErrorState, LinkButton, Loading, Neon, Panel, Words } from "@/components/ui/basics";
import { Field, Input, Textarea } from "@/components/ui/form";
import { useToast } from "@/components/ui/overlay";
import { api, errorText } from "@/lib/api";
import { minutesText, timeAgo } from "@/lib/format";
import type { LessonPage, Plan } from "@/lib/types";
import { refresh, setData, useData } from "@/lib/use-data";

type Kind = "learn" | "practise" | "build" | "revise";

function Step({ lesson, kind, icon: Icon, title, minutes, children, withNotes, withLink }: { lesson: LessonPage; kind: Kind; icon: LucideIcon; title: string; minutes?: number; children: ReactNode; withNotes?: boolean; withLink?: boolean }) {
  const saved = lesson.progress[`${lesson.skill}:${kind}`];
  const [notes, setNotes] = useState(saved?.notes ?? "");
  const [link, setLink] = useState(saved?.link ?? "");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const mark = useRef<HTMLSpanElement>(null);
  const done = saved?.done ?? false;
  const update = async (value: boolean) => {
    setBusy(true);
    setError("");
    try {
      const { plan } = await api<{ plan: Plan | null }>(`/lessons/${lesson.skill}/${kind}`, { method: "PUT", body: { done: value, notes, link: link.trim() } });
      if (plan) setData("/curriculum", plan);
      await refresh(`/lessons/${lesson.skill}`, "/dashboard", "/planner", "/progress");
      if (value) sparks(mark.current, 40);
      toast(value ? "Step done. Nice work." : "Marked as not done.");
    } catch (e) {
      setError(errorText(e));
    }
    setBusy(false);
  };
  return (
    <Panel className={done ? "border-solar/40" : undefined}>
      <div className="flex items-start gap-4">
        <span
          ref={mark}
          className={`relative z-10 grid size-12 shrink-0 place-items-center rounded-full border-2 transition duration-500 ${done ? "border-solar bg-solar text-void shadow-[0_0_28px_-2px_var(--color-molten)]" : "border-violet/60 bg-raised text-violet"}`}
        >
          {done ? <Check className="pop size-6" aria-hidden /> : <Icon className="size-5.5" aria-hidden />}
        </span>
        <div className="min-w-0 flex-1">
          <h2 className="text-xl font-semibold">
            {title}
            {done && <span className="sr-only"> (done)</span>}
          </h2>
          {minutes && <p className="text-muted text-sm">About {minutesText(minutes)}</p>}
          <div className="mt-3 max-w-[68ch] space-y-3 leading-relaxed">{children}</div>
          {withLink && (
            <Field label="Link to your work (optional)" className="mt-4 max-w-xl" error={error}>
              {(ids) => <Input {...ids} type="url" placeholder="https://github.com/you/project" value={link} onChange={(e) => setLink(e.target.value)} />}
            </Field>
          )}
          {withNotes && (
            <Field label="Your notes" className="mt-4 max-w-xl">
              {(ids) => <Textarea {...ids} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="What did you find out?" />}
            </Field>
          )}
          {error && !withLink && (
            <p role="alert" className="mt-2 text-[#ff8fa3]">
              {error}
            </p>
          )}
          <Button look={done ? "quiet" : "outline"} size="sm" busy={busy} className="mt-4" onClick={() => update(!done)}>
            {done ? "Mark as not done" : "Mark as done"}
          </Button>
        </div>
      </div>
    </Panel>
  );
}

function Helper({ skill }: { skill: string }) {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<{ explanation: string; example: string; check_yourself: string[] } | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const ask = async () => {
    setBusy(true);
    setError("");
    try {
      setAnswer(await api(`/lessons/${skill}/help`, { body: { question } }));
    } catch (e) {
      setError(errorText(e));
    }
    setBusy(false);
  };
  return (
    <Panel>
      <h2 className="text-lg font-semibold">Something unclear?</h2>
      <form
        className="mt-3 space-y-3"
        onSubmit={(e) => {
          e.preventDefault();
          void ask();
        }}
      >
        <Field label="Your question" error={error}>
          {(ids) => <Textarea {...ids} value={question} maxLength={500} onChange={(e) => setQuestion(e.target.value)} />}
        </Field>
        <Button type="submit" look="outline" size="sm" busy={busy} disabled={question.trim().length < 3}>
          Explain it
        </Button>
      </form>
      {answer && (
        <div className="mt-4 space-y-3 text-[15px] leading-relaxed" role="status">
          <Badge tone="violet">Generated explanation, may contain mistakes</Badge>
          <p>{answer.explanation}</p>
          <p className="border-violet/50 border-l-2 pl-3">{answer.example}</p>
          <ul className="list-disc space-y-1 pl-5">
            {answer.check_yourself.map((q) => (
              <li key={q}>{q}</li>
            ))}
          </ul>
        </div>
      )}
    </Panel>
  );
}

export default function LessonView() {
  const { skill } = useParams<{ skill: string }>();
  const { data: lesson, error, reload } = useData<LessonPage>(`/lessons/${skill}`);
  if (error && !lesson) return <ErrorState message={error.message} retry={reload} />;
  if (!lesson) return <Loading />;
  const minutes = (kind: string) => lesson.lessons.find((l) => l.kind === kind)?.minutes;
  const latest = lesson.attempts[0];
  const passed = Boolean(latest && latest.score >= lesson.pass_score);
  return (
    <>
      <Link href="/learn" className="text-muted hover:text-soft mb-4 inline-flex min-h-9 items-center gap-2 text-sm">
        <ArrowLeft className="size-4" aria-hidden /> My plan
      </Link>
      <header className="relative isolate mb-7 pt-3 pb-3 sm:pt-6">
        <Planet />
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-4xl font-semibold sm:text-5xl">
            <Words text={lesson.name} />
          </h1>
          <Badge tone={lesson.level === "None" ? "neutral" : "warn"}>{lesson.level === "None" ? "New to you" : `Your level: ${lesson.level}`}</Badge>
        </div>
        {lesson.why && <p className="text-muted mt-2 max-w-2xl">{lesson.why}</p>}
      </header>
      <div className="grid gap-6 xl:grid-cols-[1fr_20rem]">
        <div className="space-y-4">
          {lesson.needs_revision && (
            <Step lesson={lesson} kind="revise" icon={RotateCcw} title="Revisit the basics" minutes={minutes("revise")} withNotes>
              <p>Your recent results show that this needs another look. Read the explanation below once more, then write down in your own words the part that caught you out.</p>
            </Step>
          )}
          <Step lesson={lesson} kind="learn" icon={BookOpen} title="Understand it" minutes={minutes("learn")}>
            {lesson.written ? (
              <>
                <p className="text-lg">{lesson.intro}</p>
                <p className="font-medium">After this you should be able to:</p>
                <ul className="marker:text-solar list-disc space-y-1.5 pl-5">
                  {lesson.objectives.map((o) => (
                    <li key={o}>{o}</li>
                  ))}
                </ul>
              </>
            ) : (
              <p>We have not written a full lesson for this topic yet. Start with the official resource below and note the three ideas you would explain to a friend.</p>
            )}
            {lesson.resources.map((r) => (
              <a key={r.url} href={r.url} target="_blank" rel="noreferrer" className="border-line hover:border-violet/60 group flex items-center gap-3 rounded-xl border p-3.5 transition hover:translate-x-1">
                <span className="min-w-0 flex-1">
                  <span className="block font-medium">{r.title}</span>
                  <span className="text-muted block text-sm">
                    {r.publisher}. {r.verified ? `Link checked ${timeAgo(r.checked_at)}` : "Link not checked automatically yet"}
                  </span>
                </span>
                <ExternalLink className="text-violet size-4.5 shrink-0" aria-hidden />
              </a>
            ))}
          </Step>
          <Step lesson={lesson} kind="practise" icon={FlaskConical} title="Practise it" minutes={minutes("practise")} withNotes>
            <p>{lesson.exercise || `Choose one small task from a job you like that needs ${lesson.name}, and do it from start to finish. Note what you had to look up.`}</p>
          </Step>
          {lesson.project && (
            <Step lesson={lesson} kind="build" icon={Hammer} title="Build something" minutes={minutes("build")} withLink>
              <p>{lesson.project}</p>
              <p className="text-muted text-[15px]">
                When it is ready, add it to{" "}
                <Link href="/profile" className="text-solar underline decoration-solar/45 underline-offset-3 transition hover:decoration-solar">
                  your profile
                </Link>{" "}
                so it counts as evidence.
              </p>
            </Step>
          )}
          {lesson.has_check ? (
            <Neon tone={passed ? "solar" : "coral"} className="neon-live flex flex-wrap items-center gap-5 p-6">
              <ListChecks className="text-solar size-10" aria-hidden />
              <div className="min-w-56 flex-1">
                <h2 className="text-xl font-semibold">Check your knowledge</h2>
                <p className="text-muted mt-1">
                  {latest ? `Last result: ${latest.score} percent, ${timeAgo(latest.at)}. ` : "A few questions, about five minutes. "}
                  {passed ? "This level is confirmed." : `You need ${lesson.pass_score} percent.`}
                </p>
              </div>
              <LinkButton look={passed ? "outline" : "cta"} href={`/learn/${skill}/check`}>
                {latest ? "Take it again" : "Start check"}
              </LinkButton>
            </Neon>
          ) : null}
          <p className="text-muted text-sm">{lesson.mastery}</p>
        </div>
        <aside className="space-y-5">
          {lesson.prerequisites.length > 0 && (
            <Panel>
              <h2 className="text-lg font-semibold">Helpful to know first</h2>
              <ul className="mt-2 flex flex-wrap gap-2">
                {lesson.prerequisites.map((p) => (
                  <li key={p.skill}>
                    <Link href={`/learn/${p.skill}`} className="border-line hover:border-violet/60 inline-flex min-h-10 items-center rounded-full border px-3.5 text-sm">
                      {p.name}
                    </Link>
                  </li>
                ))}
              </ul>
            </Panel>
          )}
          <Panel>
            <h2 className="text-lg font-semibold">Test it in conversation</h2>
            <p className="text-muted mt-1 text-[15px]">A short interview that starts with {lesson.name}.</p>
            <LinkButton look="outline" size="sm" className="mt-3" href={`/interviews?focus=${skill}`}>
              Practise interview
            </LinkButton>
          </Panel>
          {lesson.helper_available && <Helper skill={skill} />}
        </aside>
      </div>
    </>
  );
}
