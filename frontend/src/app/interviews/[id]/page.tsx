"use client";

import clsx from "clsx";
import { ArrowRight, Clock, Play, X } from "lucide-react";
import Image from "next/image";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import art from "../../../../public/art/interviewer.webp";
import { LogoMark } from "@/components/layout/logo";
import { Button, ErrorState, LinkButton, Loading, Neon, ProgressBar } from "@/components/ui/basics";
import { Textarea } from "@/components/ui/form";
import { Confirm } from "@/components/ui/overlay";
import { Private } from "@/features/private";
import { api, errorText } from "@/lib/api";
import { runInSandbox, type RunResult } from "@/lib/sandbox";
import type { CodeProblem, InterviewHeader, InterviewQuestion, InterviewView } from "@/lib/types";
import { refresh, setData, useData } from "@/lib/use-data";

function Timer({ seconds }: { seconds: number }) {
  const [left, setLeft] = useState(seconds);
  useEffect(() => {
    const end = Date.now() + seconds * 1000;
    const timer = setInterval(() => setLeft(Math.max(0, Math.round((end - Date.now()) / 1000))), 1000);
    return () => clearInterval(timer);
  }, [seconds]);
  const over = left === 0;
  return (
    <span role="timer" className={clsx("inline-flex min-h-9 items-center gap-2 rounded-full border px-3.5 text-sm font-semibold tabular-nums", left < 120 ? "border-coral/60 bg-coral/10" : "border-line")}>
      <Clock className="size-4" aria-hidden />
      {over ? "Time is up, finish when ready" : `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`}
    </span>
  );
}

/** Writes a test value the way Python would. */
function show(value: unknown): string {
  if (value === null) return "None";
  if (typeof value === "boolean") return value ? "True" : "False";
  if (Array.isArray(value)) return `[${value.map(show).join(", ")}]`;
  if (typeof value === "object") return `{${Object.entries(value as object).map(([k, v]) => `${JSON.stringify(k)}: ${show(v)}`).join(", ")}}`;
  return JSON.stringify(value);
}

function Coding({ problem, code, onCode, run, onRun, busy }: { problem: CodeProblem; code: string; onCode: (code: string) => void; run: RunResult | null; onRun: () => void; busy: boolean }) {
  const passed = run?.results.filter((r) => r.passed).length ?? 0;
  return (
    <div className="grid gap-5 lg:grid-cols-2">
      <div>
        <p className="text-lg leading-relaxed">{problem.statement}</p>
        <h3 className="mt-4 font-semibold">Examples</h3>
        <ul className="mt-1.5 space-y-1.5 font-mono text-sm">
          {problem.examples.map((e) => (
            <li key={show(e.input)} className="bg-raised overflow-x-auto rounded-lg px-3 py-2 whitespace-nowrap">
              {problem.function}({e.input.map(show).join(", ")}) = {show(e.output)}
            </li>
          ))}
        </ul>
        <h3 className="mt-4 font-semibold">Limits</h3>
        <ul className="marker:text-violet text-muted mt-1 list-disc pl-5">
          {problem.constraints.map((c) => (
            <li key={c}>{c}</li>
          ))}
        </ul>
      </div>
      <div>
        <label htmlFor="code" className="mb-1.5 block text-sm font-medium">
          Your Python code
        </label>
        <Textarea
          id="code"
          spellCheck={false}
          autoCapitalize="off"
          className="min-h-72 font-mono !text-[14px]"
          value={code}
          onChange={(e) => onCode(e.target.value)}
          onKeyDown={(e) => {
            if (e.key !== "Tab" || e.shiftKey) return;
            e.preventDefault();
            const { selectionStart: a, selectionEnd: b, value } = e.currentTarget;
            const box = e.currentTarget;
            onCode(`${value.slice(0, a)}    ${value.slice(b)}`);
            requestAnimationFrame(() => box.setSelectionRange(a + 4, a + 4));
          }}
          aria-describedby="code-hint"
        />
        <p id="code-hint" className="text-muted mt-1.5 text-sm">
          Runs only in your browser. Tab adds spaces; press Shift and Tab to leave the editor.
        </p>
        <Button look="outline" size="sm" className="mt-3" busy={busy} onClick={onRun}>
          {!busy && <Play className="size-4" aria-hidden />} Run tests
        </Button>
        <div role="status" className="mt-3">
          {run?.error && <pre className="border-infrared/45 bg-infrared/8 overflow-x-auto rounded-xl border p-3 text-sm whitespace-pre-wrap">{run.error}</pre>}
          {run && run.results.length > 0 && (
            <>
              <p className="font-semibold">
                {passed} of {run.results.length} tests passed
              </p>
              <ul className="mt-2 space-y-1.5 text-sm">
                {run.results.map((r, i) => {
                  const test = problem.tests[i];
                  return (
                    !r.passed &&
                    test && (
                      <li key={show(test.input)} className="bg-raised overflow-x-auto rounded-lg px-3 py-2 font-mono">
                        {test.input.map(show).join(", ")}: expected {show(test.output)}, got {r.error || r.actual}
                      </li>
                    )
                  );
                })}
              </ul>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function Question({ session, question, onNext }: { session: InterviewView; question: InterviewQuestion; onNext: (view: InterviewView) => void }) {
  const [answer, setAnswer] = useState("");
  const [code, setCode] = useState(question.problem?.starter ?? "");
  const [run, setRun] = useState<RunResult | null>(null);
  const [busy, setBusy] = useState<"" | "send" | "run">("");
  const [error, setError] = useState("");
  const opened = useRef(0);
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    opened.current = Date.now();
    heading.current?.focus();
  }, []);
  const test = async () => {
    if (!question.problem) return null;
    setBusy("run");
    const result = await runInSandbox(code, question.problem);
    setRun(result);
    setBusy("");
    return result;
  };
  const send = async (skipped: boolean) => {
    setError("");
    if (!skipped && !answer.trim() && (!question.problem || code.trim() === question.problem.starter.trim())) return setError("Write an answer first, or skip this question.");
    let result = run;
    if (question.problem && !skipped && !result) result = await test();
    setBusy("send");
    try {
      const view = await api<InterviewView>(`/interviews/${session.id}/answers`, {
        body: {
          question_id: question.id,
          answer,
          code: question.problem ? code : "",
          tests_passed: result && !result.error ? result.results.filter((r) => r.passed).length : question.problem && result?.error ? 0 : null,
          skipped,
          seconds: Math.min(7200, Math.round((Date.now() - opened.current) / 1000)),
        },
      });
      onNext(view);
    } catch (e) {
      setError(errorText(e));
      setBusy("");
    }
  };
  return (
    <div>
      <div className={clsx("grid items-start gap-6", !question.problem && "md:grid-cols-[11rem_1fr]")}>
        {!question.problem && <Image src={art} alt="" className="border-violet/50 hidden aspect-[4/5] w-full rounded-2xl border object-cover object-top md:block" />}
        <div className="border-violet/50 bg-surface/90 relative rounded-3xl border p-5 sm:p-7">
          {question.is_follow_up && <p className="text-solar mb-1 text-sm font-semibold">Follow-up</p>}
          <h1 ref={heading} tabIndex={-1} className="text-2xl leading-snug font-semibold outline-none sm:text-[1.7rem]">
            {question.prompt}
          </h1>
        </div>
      </div>
      <div className="mt-6 space-y-5">
        {question.problem && <Coding problem={question.problem} code={code} run={run} busy={busy === "run"} onRun={test} onCode={(value) => { setCode(value); setRun(null); }} />}
        <div>
          <label htmlFor="answer" className="mb-1.5 block font-medium">
            {question.problem ? "Explain your approach and its cost" : "Your answer"}
          </label>
          <Textarea id="answer" className={clsx("text-base", question.problem ? "min-h-24" : "min-h-52")} value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder={session.mode === "behavioural" ? "Describe one real situation: what happened, what you had to do, what you did, and the result." : "Answer as you would speak. Say why, and give an example."} aria-describedby={error ? "answer-error" : undefined} />
          {error && (
            <p id="answer-error" role="alert" className="mt-1.5 text-[#ff8fa3]">
              {error}
            </p>
          )}
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Button look="quiet" disabled={Boolean(busy)} onClick={() => send(true)}>
            Skip question
          </Button>
          <Button size="lg" busy={busy === "send"} disabled={busy === "run"} onClick={() => send(false)}>
            Submit answer <ArrowRight className="size-5" aria-hidden />
          </Button>
        </div>
      </div>
    </div>
  );
}

function Session({ session }: { session: InterviewView }) {
  const router = useRouter();
  const [leaving, setLeaving] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const question = session.questions.find((q) => q.id === session.current);
  const answered = session.questions.filter((q) => q.answered).length;
  const finish = async () => {
    setBusy(true);
    setError("");
    try {
      const done = await api<InterviewHeader & { plan_changed: boolean }>(`/interviews/${session.id}/finish`, { method: "POST" });
      void refresh("/interviews", "/dashboard", "/curriculum", "/progress", "/planner");
      router.replace(done.status === "completed" ? `/interviews/${session.id}/report${done.plan_changed ? "?plan=updated" : ""}` : "/interviews");
    } catch (e) {
      setError(errorText(e));
      setBusy(false);
    }
  };
  return (
    <div className="mx-auto flex min-h-dvh max-w-5xl flex-col px-4 pb-10 sm:px-8">
      <header className="flex flex-wrap items-center gap-x-5 gap-y-3 py-5">
        <LogoMark className="size-9" />
        <p className="min-w-0 flex-1">
          <span className="font-display block truncate font-semibold">{session.mode_name} interview</span>
          <span className="text-muted block truncate text-sm">
            {session.job?.title ?? session.role}
            {session.company && `, ${session.company.name}`}
          </span>
        </p>
        <Timer seconds={session.seconds_left} />
        <Button look="quiet" size="sm" onClick={() => setLeaving(true)}>
          <X className="size-4" aria-hidden /> End
        </Button>
      </header>
      <div className="mb-8 flex items-center gap-4">
        <ProgressBar value={(100 * answered) / session.questions.length} label="Interview progress" className="flex-1" />
        <span className="text-muted text-sm">
          {Math.min(answered + 1, session.questions.length)} of {session.questions.length}
        </span>
      </div>
      <main className="flex-1">
        {question ? (
          <Question key={question.id} session={session} question={question} onNext={(view) => setData(`/interviews/${session.id}`, view)} />
        ) : (
          <Neon tone="solar" className="mx-auto max-w-xl p-8 text-center">
            <h1 className="text-3xl font-semibold">That was the last question</h1>
            <p className="text-muted mt-2">Your report shows what worked, what was missing and what to revise.</p>
            {error && (
              <p role="alert" className="mt-3 text-[#ff8fa3]">
                {error}
              </p>
            )}
            <Button size="lg" className="mt-6" busy={busy} onClick={finish}>
              See my report
            </Button>
          </Neon>
        )}
      </main>
      <Confirm open={leaving} onClose={() => setLeaving(false)} onConfirm={finish} busy={busy} title="End this interview?" action="End and get my report">
        <p>{answered ? "You get a report on the questions you answered." : "You have not answered anything yet, so there will be no report."}</p>
        <p className="mt-2">
          To take a break instead, close this page. You can continue within a day from{" "}
          <button type="button" className="text-solar underline" onClick={() => router.push("/interviews")}>
            Mock Interviews
          </button>
          .
        </p>
        {error && <p className="mt-2 text-[#ff8fa3]">{error}</p>}
      </Confirm>
    </div>
  );
}

function InterviewContent() {
  const { id } = useParams<{ id: string }>();
  const { data, error, reload } = useData<InterviewView>(`/interviews/${id}`);
  if (error && !data) return <ErrorState message={error.message} retry={reload} />;
  if (!data) return <Loading />;
  if (data.status === "active") return <Session session={data} />;
  return (
    <div className="grid min-h-dvh place-items-center p-6 text-center">
      <div>
        <h1 className="text-3xl font-semibold">This interview has ended</h1>
        <div className="mt-5 flex justify-center gap-2">
          {data.status === "completed" && <LinkButton href={`/interviews/${id}/report`}>See the report</LinkButton>}
          <LinkButton look="outline" href="/interviews">
            Mock Interviews
          </LinkButton>
        </div>
      </div>
    </div>
  );
}

export default function InterviewPage() {
  return (
    <Private>
      <InterviewContent />
    </Private>
  );
}
