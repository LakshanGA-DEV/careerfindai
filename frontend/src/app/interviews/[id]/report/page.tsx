"use client";

import { CircleAlert, CircleCheck, CirclePlus, TrendingDown, TrendingUp } from "lucide-react";
import { useParams, useSearchParams } from "next/navigation";
import { Suspense, useEffect } from "react";
import { sparks } from "@/components/motion/sparks";
import { Badge, Disclosure, ErrorState, LinkButton, Loading, Neon, Panel, ProgressBar, Ring } from "@/components/ui/basics";
import { Private } from "@/features/private";
import { timeAgo } from "@/lib/format";
import type { InterviewReport } from "@/lib/types";
import { useData } from "@/lib/use-data";

function Points({ title, items, icon: Icon, color }: { title: string; items: string[]; icon: typeof CircleCheck; color: string }) {
  if (!items.length) return null;
  return (
    <div>
      <h3 className="font-semibold">{title}</h3>
      <ul className="mt-2 space-y-2">
        {items.map((item) => (
          <li key={item} className="flex gap-2.5">
            <Icon className={`mt-0.5 size-5 shrink-0 ${color}`} aria-hidden /> <span>{item}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function ReportContent() {
  const { id } = useParams<{ id: string }>();
  const params = useSearchParams();
  const { data, error, reload } = useData<InterviewReport>(`/interviews/${id}/report`);
  const good = Boolean(data && data.report.overall >= 70);
  useEffect(() => {
    if (!good) return;
    const timer = setTimeout(() => sparks(null, 90), 900);
    return () => clearTimeout(timer);
  }, [good]);
  if (error && !data) return <ErrorState message={error.message} retry={reload} />;
  if (!data) return <Loading />;
  const { report, previous } = data;
  const change = previous ? report.overall - previous.score : 0;
  const revise = report.revise[0];
  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <Neon className="neon-live p-6 sm:p-8">
        <p className="text-muted">
          {data.mode_name}, {data.job?.title ?? data.role}
          {data.company && `, ${data.company.name}`}
        </p>
        <div className="mt-3 grid items-center gap-7 sm:grid-cols-[auto_1fr]">
          <div className="mx-auto">
            <Ring value={report.overall} size={176} label="Practice score" />
            <h1 className="mt-4 text-center text-xl font-semibold">Practice score</h1>
            {previous && (
              <p className="mt-1 flex items-center justify-center gap-1.5 text-sm">
                {change >= 0 ? <TrendingUp className="text-solar size-4" aria-hidden /> : <TrendingDown className="text-coral size-4" aria-hidden />}
                {change === 0 ? "Same as last time" : `${Math.abs(change)} ${change > 0 ? "higher" : "lower"} than last time`}
              </p>
            )}
          </div>
          <ul className="space-y-3">
            {report.dimensions.map((d) => (
              <li key={d.key}>
                <div className="mb-1 flex justify-between text-sm">
                  <span className="font-medium">{d.name}</span>
                  <span className="text-muted">{d.score}</span>
                </div>
                <ProgressBar value={d.score} label={d.name} />
              </li>
            ))}
          </ul>
        </div>
        <div className="mt-7 flex flex-wrap gap-2.5">
          {revise ? <LinkButton href={`/learn/${revise.skill}`}>Revise {revise.name}</LinkButton> : <LinkButton href="/interviews">Practise again</LinkButton>}
          {revise && (
            <LinkButton look="outline" href={`/interviews?focus=${revise.skill}`}>
              Practise {revise.name} again
            </LinkButton>
          )}
        </div>
        {params.get("plan") === "updated" && <p className="border-solar/45 bg-solar/10 mt-5 rounded-xl border px-4 py-3">Your learning plan was updated, because the same topic has been difficult more than once.</p>}
      </Neon>
      <Panel className="grid gap-6 sm:grid-cols-2">
        <Points title="What worked" items={report.strengths} icon={CircleCheck} color="text-solar" />
        <Points title="What to work on" items={report.improve} icon={CirclePlus} color="text-molten" />
        {!report.strengths.length && !report.improve.length && <p>Answer a little more next time to get useful feedback.</p>}
      </Panel>
      <section>
        <h2 className="mb-3 text-2xl font-semibold">Question by question</h2>
        <div className="space-y-3">
          {data.questions.map((q, i) => (
            <Disclosure
              key={q.id}
              open={i === 0}
              title={
                <>
                  {q.is_follow_up && <span className="text-solar">Follow-up: </span>}
                  {q.prompt}
                </>
              }
              hint={q.skipped ? "Skipped" : `${q.score} of 100`}
            >
              <div className="space-y-5">
                {!q.skipped && (
                  <div>
                    <h3 className="font-semibold">Your answer</h3>
                    {q.answer && <p className="text-muted mt-1 whitespace-pre-wrap">{q.answer}</p>}
                    {q.code && <pre className="bg-raised mt-2 overflow-x-auto rounded-xl p-4 text-sm">{q.code}</pre>}
                    {q.tests && (
                      <p className="mt-2">
                        <Badge tone={q.tests.passed === q.tests.total ? "good" : "warn"}>
                          {q.tests.passed} of {q.tests.total} tests passed in your browser
                        </Badge>
                      </p>
                    )}
                  </div>
                )}
                <Points title="Good" items={q.feedback.strengths} icon={CircleCheck} color="text-solar" />
                <Points title="Not quite right" items={q.feedback.incorrect} icon={CircleAlert} color="text-infrared" />
                <Points title="Missing" items={q.feedback.missing} icon={CirclePlus} color="text-molten" />
                {q.feedback.example_answer && (
                  <div>
                    <h3 className="font-semibold">A strong answer</h3>
                    {q.feedback.example_answer.includes("\ndef ") ? (
                      <pre className="bg-raised mt-2 overflow-x-auto rounded-xl p-4 text-sm whitespace-pre-wrap">{q.feedback.example_answer}</pre>
                    ) : (
                      <p className="border-violet/60 mt-2 border-l-2 pl-4 leading-relaxed">{q.feedback.example_answer}</p>
                    )}
                  </div>
                )}
                <p className="text-muted text-sm">Reviewed by: {q.reviewed_by.toLowerCase()}</p>
              </div>
            </Disclosure>
          ))}
        </div>
      </section>
      <Disclosure title="How to read this report">
        <ul className="marker:text-violet list-disc space-y-1.5 pl-5">
          {data.limits.map((l) => (
            <li key={l}>{l}</li>
          ))}
        </ul>
        <p className="text-muted mt-3 text-sm">Finished {timeAgo(data.finished_at)}.</p>
      </Disclosure>
    </div>
  );
}

export default function ReportPage() {
  return (
    <Private>
      <Suspense fallback={<Loading />}>
        <ReportContent />
      </Suspense>
    </Private>
  );
}
