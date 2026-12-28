"use client";

import { CircleCheck, Eye, PartyPopper } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useState } from "react";
import { Badge, Button, EmptyState, ErrorState, LinkButton, Loading, Neon, PageHeader, ProgressBar, RichText } from "@/components/ui/basics";
import { Chips } from "@/components/ui/form";
import { plural } from "@/lib/format";
import type { Mistake } from "@/lib/types";
import { useData } from "@/lib/use-data";

const keyOf = (m: Mistake) => `${m.skill}:${m.id}`;

function Cards({ rows }: { rows: Mistake[] }) {
  const [queue, setQueue] = useState(rows);
  const [open, setOpen] = useState(false);
  const card = queue[0];
  const next = (known: boolean) => {
    if (!card) return;
    setOpen(false);
    setQueue(known ? queue.slice(1) : [...queue.slice(1), card]);
  };
  if (!card)
    return (
      <Neon tone="solar" className="p-7 text-center">
        <CircleCheck className="text-solar mx-auto size-12" aria-hidden />
        <h2 className="mt-3 text-2xl font-semibold">You went through all of them</h2>
        <p className="text-muted mx-auto mt-2 max-w-md">Take the check again to prove it. A question leaves this list when you answer it right there.</p>
        <div className="mt-5 flex flex-wrap justify-center gap-2">
          {[...new Map(rows.map((r) => [r.skill, r.name]))].slice(0, 4).map(([skill, name]) => (
            <LinkButton key={skill} look="outline" href={`/learn/${skill}/check`}>
              {name} check
            </LinkButton>
          ))}
          <Button look="quiet" onClick={() => setQueue(rows)}>
            Start over
          </Button>
        </div>
      </Neon>
    );
  return (
    <>
      <div className="mb-4 flex items-center gap-3">
        <ProgressBar value={(100 * (rows.length - queue.length)) / rows.length} label="Questions you know now" className="flex-1" />
        <span className="text-muted text-sm">{plural(queue.length, "question")} left</span>
      </div>
      <AnimatePresence mode="popLayout" initial={false}>
        <motion.article
          key={keyOf(card) + queue.length}
          initial={{ opacity: 0, x: 60 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -60, transition: { duration: 0.15 } }}
          transition={{ duration: 0.38, ease: [0.16, 1, 0.3, 1] }}
        >
          <Neon tone={open ? "solar" : "violet"} className="p-6 sm:p-8">
            <Badge tone="violet">{card.name}</Badge>
            <h2 className="mt-4 text-xl leading-snug font-semibold">
              <RichText text={card.question} />
            </h2>
            {open ? (
              <div className="mt-5" role="status">
                <p className="text-lg">
                  <strong className="text-solar font-semibold">Answer: </strong>
                  <RichText text={card.answer} />
                </p>
                <p className="text-muted mt-2">
                  <RichText text={card.explanation} />
                </p>
                {card.chosen && (
                  <p className="text-muted mt-3 text-sm">
                    Last time you chose: <RichText text={card.chosen} />
                  </p>
                )}
                <div className="mt-6 flex flex-wrap gap-2.5">
                  <Button onClick={() => next(true)}>I know it now</Button>
                  <Button look="outline" onClick={() => next(false)}>
                    Show it again later
                  </Button>
                </div>
              </div>
            ) : (
              <>
                <p className="text-muted mt-4">Say the answer to yourself first.</p>
                <Button className="mt-5" onClick={() => setOpen(true)}>
                  <Eye className="size-4.5" aria-hidden /> Show the answer
                </Button>
              </>
            )}
          </Neon>
        </motion.article>
      </AnimatePresence>
    </>
  );
}

export default function MistakesPage() {
  const { data, error, reload } = useData<Mistake[]>("/mistakes");
  const [skill, setSkill] = useState("");
  if (error && !data) return <ErrorState message={error.message} retry={reload} />;
  if (!data) return <Loading rows={2} />;
  if (!data.length)
    return (
      <EmptyState icon={PartyPopper} title="No mistakes to review" action={<LinkButton href="/learn">Back to my plan</LinkButton>}>
        Questions you get wrong in a check are collected here, so you can come back to them.
      </EmptyState>
    );
  const topics = [...new Map(data.map((m) => [m.skill, m.name]))];
  const rows = skill ? data.filter((m) => m.skill === skill) : data;
  return (
    <div className="mx-auto max-w-3xl">
      <PageHeader title="Learn from mistakes" lead={`${plural(data.length, "question")} you got wrong the last time you saw ${data.length === 1 ? "it" : "them"}.`} />
      {topics.length > 1 && (
        <div className="mb-5">
          <Chips label="Topic" options={[{ value: "", label: "All topics" }, ...topics.map(([value, label]) => ({ value, label }))]} value={[skill]} onChange={(v) => setSkill(v[0] ?? "")} />
        </div>
      )}
      <Cards key={`${skill}-${rows.map(keyOf).join()}`} rows={rows} />
    </div>
  );
}
