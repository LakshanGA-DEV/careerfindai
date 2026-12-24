"use client";

import clsx from "clsx";
import { ArrowRight, Clock, Mic, Play, Square, Volume2, VolumeX, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import Image from "next/image";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import art from "../../../../public/art/interviewer.webp";
import { LogoMark } from "@/components/layout/logo";
import { sparks } from "@/components/motion/sparks";
import { Button, ErrorState, LinkButton, Loading, Neon, ProgressBar, Words } from "@/components/ui/basics";
import { Textarea } from "@/components/ui/form";
import { Confirm } from "@/components/ui/overlay";
import { Private } from "@/features/private";
import { api, errorText } from "@/lib/api";
import { keepAnswer, readAnswer } from "@/lib/draft";
import { readsAloud, setReadsAloud, useDictation, useReader } from "@/lib/voice";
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
  if (typeof value === "object")
    return `{${Object.entries(value as object)
      .map(([k, v]) => `${JSON.stringify(k)}: ${show(v)}`)
      .join(", ")}}`;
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
              <div className="mb-2 flex flex-wrap gap-1.5" aria-hidden>
                {run.results.map((r, i) => (
                  <span key={i} className={clsx("pop size-3.5 rounded-full", r.passed ? "bg-solar shadow-[0_0_12px_var(--color-molten)]" : "bg-infrared/70")} style={{ animationDelay: `${i * 70}ms` }} />
                ))}
              </div>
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

const BARS = Array.from({ length: 22 }, (_, i) => (i * 7) % 11);

function Wave({ on, className }: { on: boolean; className?: string }) {
  return (
    <div className={clsx("wave flex items-center justify-center gap-1", className)} data-on={on} aria-hidden>
      {BARS.map((step, i) => (
        <span key={i} style={{ "--i": step } as React.CSSProperties} />
      ))}
    </div>
  );
}

const countWords = (text: string) => text.match(/[\w'-]+/g)?.length ?? 0;

/** How full the answer is, in words. Only a guide, so it never blocks anyone. */
function Length({ words, low, high }: { words: number; low: number; high: number }) {
  const line = words === 0 ? `Most good answers have ${low} to ${high} words.` : words < low ? "A little more detail would help." : words <= high ? "A good length." : "Good and long. Is the main point first?";
  return (
    <p className="text-muted mt-2 flex items-center gap-3 text-sm" id="answer-length">
      <span className="bg-line/70 h-1.5 w-24 overflow-hidden rounded-full" aria-hidden>
        <span className={clsx("block h-full rounded-full transition-all duration-500", words < low ? "bg-violet" : words <= high ? "bg-solar shadow-[0_0_10px_var(--color-molten)]" : "bg-molten")} style={{ width: `${Math.min(100, (100 * words) / low)}%` }} />
      </span>
      <span>
        {words > 0 && `${words} ${words === 1 ? "word" : "words"}. `}
        {line}
      </span>
    </p>
  );
}

function Question({ session, question, onNext }: { session: InterviewView; question: InterviewQuestion; onNext: (view: InterviewView) => void }) {
  const [draft] = useState(() => readAnswer(question.id));
  const [answer, setAnswer] = useState(draft?.answer ?? "");
  const [code, setCode] = useState(draft?.code || (question.problem?.starter ?? ""));
  const [run, setRun] = useState<RunResult | null>(null);
  const [busy, setBusy] = useState<"" | "send" | "run">("");
  const [error, setError] = useState("");
  const opened = useRef(0);
  const heading = useRef<HTMLHeadingElement>(null);
  const reader = useReader();
  const voice = useDictation((sentence) => setAnswer((text) => (text.trim() ? `${text.trimEnd()} ${sentence}` : sentence)));
  const { read } = reader;
  const spoken = question.problem ? `${question.prompt}. ${question.problem.statement}` : question.prompt;
  useEffect(() => {
    opened.current = Date.now();
    heading.current?.focus();
    if (readsAloud()) read(spoken);
  }, [read, spoken]);
  useEffect(() => keepAnswer(question.id, answer || (question.problem && code !== question.problem.starter) ? { answer, code } : null), [question, answer, code]);
  const speak = () => {
    if (reader.speaking) {
      setReadsAloud(false);
      return reader.stop();
    }
    setReadsAloud(true);
    voice.stop();
    read(spoken);
  };
  const dictate = () => {
    if (voice.listening) return voice.stop();
    reader.stop();
    voice.start();
  };
  const test = async () => {
    if (!question.problem) return null;
    setBusy("run");
    const result = await runInSandbox(code, question.problem);
    setRun(result);
    setBusy("");
    if (!result.error && result.results.length && result.results.every((r) => r.passed)) sparks(null, 70);
    return result;
  };
  const send = async (skipped: boolean) => {
    setError("");
    voice.stop();
    reader.stop();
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
      keepAnswer(question.id, null);
      onNext(view);
    } catch (e) {
      setError(errorText(e));
      setBusy("");
    }
  };
  return (
    <div>
      <div className={clsx("grid items-start gap-6", !question.problem && "md:grid-cols-[11rem_1fr]")}>
        {!question.problem && (
          <div className="hidden md:block">
            <div className="aura isolate" data-on={reader.speaking}>
              <Image src={art} alt="" className={clsx("aspect-[4/5] w-full rounded-2xl border object-cover object-top transition duration-500", reader.speaking ? "border-solar shadow-[0_0_46px_-6px_var(--color-violet)]" : "border-violet/50")} />
            </div>
            <Wave on={reader.speaking} className="mt-3 h-7" />
          </div>
        )}
        <div className="border-violet/50 bg-surface/90 question-in relative rounded-3xl border p-5 shadow-[0_0_60px_-24px_var(--color-violet)] sm:p-7">
          {question.is_follow_up && <p className="text-solar mb-1 text-sm font-semibold">Follow-up</p>}
          <h1 ref={heading} tabIndex={-1} className="text-2xl leading-snug font-semibold outline-none sm:text-[1.7rem]">
            <Words text={question.prompt} start={2} pace={0.45} />
          </h1>
          {reader.supported && (
            <Button look="quiet" size="sm" className="mt-4 -ml-3" aria-pressed={reader.speaking} onClick={speak}>
              {reader.speaking ? <VolumeX className="size-4.5" aria-hidden /> : <Volume2 className="size-4.5" aria-hidden />}
              {reader.speaking ? "Stop reading" : "Read aloud"}
            </Button>
          )}
        </div>
      </div>
      <div className="mt-6 space-y-5">
        {question.problem && (
          <Coding
            problem={question.problem}
            code={code}
            run={run}
            busy={busy === "run"}
            onRun={test}
            onCode={(value) => {
              setCode(value);
              setRun(null);
            }}
          />
        )}
        <div>
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <label htmlFor="answer" className="font-medium">
              {question.problem ? "Explain your approach and its cost" : "Your answer"}
            </label>
            {voice.supported && (
              <Button look={voice.listening ? "danger" : "outline"} size="sm" aria-pressed={voice.listening} onClick={dictate} className={clsx(voice.listening && "recording")}>
                {voice.listening ? <Square className="size-3.5 fill-current" aria-hidden /> : <Mic className="size-4" aria-hidden />}
                {voice.listening ? "Stop speaking" : "Speak your answer"}
              </Button>
            )}
          </div>
          <AnimatePresence initial={false}>
            {voice.listening && (
              <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.35, ease: [0.16, 1, 0.3, 1] }} className="overflow-hidden">
                <div className="border-infrared/50 bg-infrared/8 mb-3 flex min-h-16 items-center gap-5 rounded-2xl border px-5 py-3">
                  <Wave on className="h-8 shrink-0" />
                  <p className="min-w-0 flex-1" aria-live="off">
                    {voice.soon || <span className="text-muted">Listening. Take your time, pauses are fine.</span>}
                  </p>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
          <Textarea
            id="answer"
            className={clsx("text-base", question.problem ? "min-h-24" : "min-h-52")}
            value={answer}
            onChange={(e) => setAnswer(e.target.value)}
            placeholder={session.mode === "behavioural" ? "Describe one real situation: what happened, what you had to do, what you did, and the result." : "Answer as you would speak. Say why, and give an example."}
            aria-describedby={error ? "answer-error" : "answer-length"}
          />
          <Length words={countWords(answer)} low={session.mode === "behavioural" ? 80 : question.problem ? 25 : 45} high={session.mode === "behavioural" ? 300 : question.problem ? 150 : 220} />
          {voice.problem && (
            <p role="alert" className="mt-2 text-[#ff8fa3]">
              {voice.problem}
            </p>
          )}
          {voice.supported && <p className="text-muted mt-1 text-sm">When you speak, your browser turns the sound into text, and some browsers use their maker&apos;s service for that. Only the text reaches CareerForge, and you can edit it first.</p>}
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
    <div className="overflow-x-clip">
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
            <Neon tone="solar" className="neon-live mx-auto max-w-xl p-8 text-center">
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
