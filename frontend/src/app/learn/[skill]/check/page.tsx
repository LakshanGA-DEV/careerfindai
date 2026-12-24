"use client";

import clsx from "clsx";
import { ArrowLeft, CircleCheck, CircleX } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Button, ErrorState, LinkButton, Loading, Neon, Panel, ProgressBar, RichText } from "@/components/ui/basics";
import { api, errorText } from "@/lib/api";
import { refresh } from "@/lib/use-data";

interface Quiz {
  name: string;
  seed: string;
  questions: { id: number; question: string; options: string[] }[];
}
interface Result {
  score: number;
  correct: number;
  total: number;
  level: string;
  passed: boolean;
  message: string;
  plan_changed: boolean;
  answers: { id: number; question: string; chosen: string; answer: string; correct: boolean; explanation: string }[];
}

export default function CheckPage() {
  const { skill } = useParams<{ skill: string }>();
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [index, setIndex] = useState(0);
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(
    () =>
      api<Quiz>(`/assessments/${skill}`)
        .then((data) => {
          setQuiz(data);
          setAnswers({});
          setIndex(0);
          setResult(null);
          setError("");
        })
        .catch((e: unknown) => setError(errorText(e))),
    [skill],
  );
  useEffect(() => {
    void load();
  }, [load]);

  if (error && !quiz) return <ErrorState message={error} retry={load} />;
  if (!quiz) return <Loading rows={2} />;

  const back = (
    <Link href={`/learn/${skill}`} className="text-muted hover:text-soft mb-4 inline-flex min-h-9 items-center gap-2 text-sm">
      <ArrowLeft className="size-4" aria-hidden /> {quiz.name}
    </Link>
  );

  if (result)
    return (
      <div className="mx-auto max-w-3xl">
        {back}
        <Neon tone={result.passed ? "solar" : "coral"} className="p-6 text-center sm:p-8">
          <p className="font-display text-6xl font-semibold">{result.score}%</p>
          <h1 className="mt-2 text-2xl font-semibold">{result.passed ? "Well done" : "Not there yet, and that is useful to know"}</h1>
          <p className="text-muted mx-auto mt-2 max-w-md">
            {result.correct} of {result.total} right. {result.message}
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-2">
            <LinkButton href="/learn">Back to my plan</LinkButton>
            <Button look="outline" onClick={load}>
              Try again
            </Button>
          </div>
        </Neon>
        <h2 className="mt-8 mb-3 text-xl font-semibold">Review</h2>
        <ol className="space-y-3">
          {result.answers.map((a) => (
            <li key={a.id} className="panel flex gap-4 p-5">
              {a.correct ? <CircleCheck className="text-solar mt-0.5 size-6 shrink-0" aria-label="Right" /> : <CircleX className="text-coral mt-0.5 size-6 shrink-0" aria-label="Wrong" />}
              <div className="min-w-0">
                <p className="font-medium">
                  <RichText text={a.question} />
                </p>
                {!a.correct && (
                  <p className="text-muted mt-1.5">
                    You chose: <RichText text={a.chosen || "nothing"} />
                  </p>
                )}
                <p className="mt-1.5">
                  Answer: <RichText text={a.answer} />
                </p>
                <p className="text-muted mt-1.5">
                  <RichText text={a.explanation} />
                </p>
              </div>
            </li>
          ))}
        </ol>
      </div>
    );

  const question = quiz.questions[index];
  if (!question) return null;
  const last = index === quiz.questions.length - 1;
  const submit = async () => {
    setBusy(true);
    try {
      setResult(await api<Result>(`/assessments/${skill}`, { body: { seed: quiz.seed, answers } }));
      void refresh("/curriculum", "/lessons", "/dashboard", "/matches", "/profile", "/progress", "/planner", "/skill-gaps");
    } catch (e) {
      setError(errorText(e));
    }
    setBusy(false);
  };
  return (
    <div className="mx-auto max-w-2xl">
      {back}
      <h1 className="text-2xl font-semibold">{quiz.name} check</h1>
      <div className="mt-3 mb-5 flex items-center gap-3">
        <ProgressBar value={(100 * index) / quiz.questions.length} label="Questions answered" className="flex-1" />
        <span className="text-muted text-sm">
          {index + 1} of {quiz.questions.length}
        </span>
      </div>
      <Panel className="sm:p-7">
        <fieldset>
          <legend className="font-display mb-5 text-xl leading-snug font-semibold">
            <RichText text={question.question} />
          </legend>
          <div className="space-y-2.5">
            {question.options.map((option) => {
              const on = answers[question.id] === option;
              return (
                <label key={option} className={clsx("flex min-h-13 cursor-pointer items-center gap-3.5 rounded-xl border px-4 py-3 transition", on ? "border-solar bg-solar/12" : "border-line hover:border-violet/60")}>
                  <input type="radio" name={`q${question.id}`} className="accent-solar size-5 shrink-0" checked={on} onChange={() => setAnswers({ ...answers, [question.id]: option })} />
                  <span className="min-w-0">
                    <RichText text={option} />
                  </span>
                </label>
              );
            })}
          </div>
        </fieldset>
        {error && (
          <p role="alert" className="mt-4 text-[#ff8fa3]">
            {error}
          </p>
        )}
        <div className="mt-6 flex justify-between gap-3">
          <Button look="quiet" disabled={index === 0} onClick={() => setIndex(index - 1)}>
            Back
          </Button>
          {last ? (
            <Button busy={busy} disabled={Object.keys(answers).length < quiz.questions.length} onClick={submit}>
              See my result
            </Button>
          ) : (
            <Button disabled={!answers[question.id]} onClick={() => setIndex(index + 1)}>
              Next
            </Button>
          )}
        </div>
      </Panel>
    </div>
  );
}
