"use client";

import clsx from "clsx";
import { motion, useMotionValue, useScroll, useSpring, useTransform } from "motion/react";
import { ArrowRight, AudioLines, Check, Crown, GraduationCap, Sparkle, type LucideIcon } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import { useRef, type ReactNode } from "react";
import heroArt from "../../public/art/hero.webp";
import { CountUp } from "@/components/motion/count-up";
import { Badge, Disclosure, ErrorState, LinkButton, Loading, Neon, Panel, ProgressBar, Ring, Words, type Tone } from "@/components/ui/basics";
import { CompanyTile, READINESS, ReadinessBadge } from "@/features/jobs";
import { QuickStart } from "@/features/quick-start";
import { useCalm } from "@/lib/calm";
import { minutesText, plural, timeAgo } from "@/lib/format";
import type { Catalog, CompanyCard, Dashboard, DataStatus, Me } from "@/lib/types";
import { useData } from "@/lib/use-data";

const EMBERS = [
  [58, 12, 0],
  [66, 26, 2.1],
  [74, 8, 3.4],
  [81, 32, 1.2],
  [88, 18, 4.3],
  [94, 28, 2.8],
  [52, 30, 5.1],
] as const;

/** The scene leans towards the pointer and sinks slower than the page, so it has depth. */
function Hero({ small }: { small?: boolean }) {
  const calm = useCalm();
  const px = useMotionValue(0);
  const py = useMotionValue(0);
  const x = useSpring(useTransform(px, [-0.5, 0.5], [16, -16]), { stiffness: 60, damping: 18 });
  const lean = useSpring(useTransform(py, [-0.5, 0.5], [10, -10]), { stiffness: 60, damping: 18 });
  const { scrollY } = useScroll();
  const sink = useTransform(scrollY, [0, 600], [0, 130]);
  const y = useTransform(() => lean.get() + sink.get());
  const textY = useTransform(scrollY, [0, 600], [0, -30]);
  return (
    <section
      className={clsx("relative isolate overflow-hidden", small ? "min-h-60 sm:min-h-72" : "min-h-80 sm:min-h-[25rem]")}
      onPointerMove={(e) => {
        const box = e.currentTarget.getBoundingClientRect();
        px.set((e.clientX - box.left) / box.width - 0.5);
        py.set((e.clientY - box.top) / box.height - 0.5);
      }}
    >
      <motion.div style={calm ? undefined : { x, y }} className="hero-art hero-zoom absolute inset-y-0 right-0 -z-10 w-full opacity-45 sm:w-[70%] sm:opacity-100">
        <Image src={heroArt} alt="A person sitting on a mountain ledge, looking towards a glowing planet on the horizon" priority sizes="(min-width: 1024px) 50rem, 100vw" className="size-full object-cover object-[70%_38%]" />
      </motion.div>
      <div aria-hidden className="absolute inset-0 -z-10">
        {EMBERS.map(([left, bottom, delay]) => (
          <span key={left} className="ember" style={{ left: `${left}%`, bottom: `${bottom}%`, animationDelay: `${delay}s` }} />
        ))}
      </div>
      <motion.div style={calm ? undefined : { y: textY }} className={clsx("max-w-2xl px-1", small ? "py-7 sm:py-11" : "py-10 sm:py-14")}>
        <Badge tone="solar" className="word bg-void/60 px-4 py-1.5 text-sm">
          <Sparkle className="size-3.5 animate-[spin_7s_linear_infinite]" aria-hidden /> Career prep platform
        </Badge>
        <h1 className={clsx("mt-5 -skew-x-6 leading-[1.06] font-semibold", small ? "text-4xl sm:text-5xl" : "text-[2.7rem] sm:text-6xl xl:text-[4.4rem]")}>
          <Words text="From Your Skills" start={1} />
          <br className="hidden sm:block" />
          <Words text="to Your" start={4} />
          <span className="word relative whitespace-nowrap" style={{ "--i": 6 } as React.CSSProperties}>
            <span className="sheen-text">Dream Job</span>
            <svg aria-hidden viewBox="0 0 300 14" preserveAspectRatio="none" className="absolute -bottom-2 left-0 h-3 w-full overflow-visible sm:-bottom-3">
              <path d="M3 10 C 80 2, 200 2, 297 7" fill="none" stroke="var(--color-molten)" strokeWidth="5" strokeLinecap="round" className="underline-draw" />
            </svg>
          </span>
        </h1>
        {!small && (
          <p className="word mt-8 max-w-md text-lg text-pretty" style={{ "--i": 8 } as React.CSSProperties}>
            Find the right companies, learn the exact skills, and practise like a real interview, all in one place.
          </p>
        )}
      </motion.div>
    </section>
  );
}

const FEATURES: { href: string; icon: LucideIcon; tone: Tone; color: string; title: string; text: string }[] = [
  { href: "/match", icon: Crown, tone: "solar", color: "text-solar", title: "Company Recommendations", text: "Real openings sorted into Reach, Target and Accessible for you" },
  { href: "/learn", icon: GraduationCap, tone: "coral", color: "text-coral", title: "Personalised Curriculum", text: "The exact skills your chosen jobs ask for, in the right order" },
  { href: "/interviews", icon: AudioLines, tone: "violet", color: "text-violet", title: "AI Mock Interviews", text: "Role-specific practice with clear feedback after every session" },
];

function Features() {
  return (
    <div className="grid gap-4 md:grid-cols-3">
      {FEATURES.map((f) => (
        <Link key={f.href} href={f.href} className="group block rounded-2xl">
          <Neon tone={f.tone} data-tilt className="h-full p-6">
            <span className="lift flex items-center gap-3.5">
              <f.icon className={clsx("size-10 shrink-0 transition duration-500 group-hover:scale-115 group-hover:-rotate-6", f.color)} style={{ filter: "drop-shadow(0 0 12px currentColor)" }} aria-hidden />
              <h2 className="text-xl leading-tight font-semibold">{f.title}</h2>
            </span>
            <p className="text-muted mt-3.5">{f.text}</p>
            <span className={clsx("mt-4 inline-flex items-center gap-2 font-semibold", f.color)}>
              Open <ArrowRight className="size-4 transition-transform duration-300 group-hover:translate-x-2" aria-hidden />
            </span>
          </Neon>
        </Link>
      ))}
    </div>
  );
}

function LiveNumbers() {
  const { data: status } = useData<DataStatus>("/jobs/status");
  const { data: catalog } = useData<Catalog>("/catalog");
  if (!status || !catalog) return null;
  const numbers = [
    { value: status.open_jobs, text: status.mode === "demo" ? "demonstration jobs to try it with" : "open technical jobs, read at the source" },
    { value: catalog.skills.length, text: "technologies recognised in job texts" },
    { value: catalog.practice.checks, text: "questions to check your knowledge" },
    { value: catalog.practice.interviews, text: "interview questions and coding tasks" },
  ];
  return (
    <dl className="grid grid-cols-2 gap-x-6 gap-y-8 py-6 lg:grid-cols-4" data-stagger>
      {numbers.map((n) => (
        <div key={n.text} className="flex flex-col-reverse justify-end">
          <dt className="text-muted mt-1 max-w-44 text-[15px]">{n.text}</dt>
          <dd className="font-display text-5xl font-semibold sm:text-6xl">
            <CountUp value={n.value} className="sheen-text" />
          </dd>
        </div>
      ))}
    </dl>
  );
}

const STEPS: { title: string; text: string; demo: ReactNode }[] = [
  {
    title: "Tell us what you know",
    text: "A role, your experience and a few skills are enough. No long forms.",
    demo: (
      <div className="flex flex-wrap gap-2" data-stagger>
        {["Python", "SQL", "Git", "React"].map((s) => (
          <Badge key={s} tone="violet" className="px-4 py-2 text-sm">
            {s}
          </Badge>
        ))}
      </div>
    ),
  },
  {
    title: "See where you fit",
    text: "Real openings, each compared with your skills. You see what matches, what is missing and why.",
    demo: (
      <div className="flex items-center gap-5">
        <Ring value={81} size={84} label="Example score" />
        <div className="space-y-2">
          <ReadinessBadge readiness="accessible" />
          <p className="text-muted text-sm">An example: 4 of 5 required skills</p>
        </div>
      </div>
    ),
  },
  {
    title: "Learn only what is missing",
    text: "Your plan starts with what several of your chosen jobs ask for, and puts the basics first.",
    demo: (
      <ul className="space-y-3">
        {[
          ["Docker", 100],
          ["REST APIs", 64],
          ["System design", 18],
        ].map(([name, value]) => (
          <li key={name}>
            <span className="mb-1.5 block text-sm">{name}</span>
            <ProgressBar value={Number(value)} label={`Example: ${name}`} />
          </li>
        ))}
      </ul>
    ),
  },
  {
    title: "Practise until it feels easy",
    text: "Answer real interview questions by typing or speaking, and get specific feedback. Weak topics return to your plan.",
    demo: (
      <div className="wave flex h-16 items-center gap-1.5" data-on="true" aria-hidden>
        {Array.from({ length: 26 }, (_, i) => (
          <span key={i} style={{ "--i": (i * 7) % 11 } as React.CSSProperties} />
        ))}
      </div>
    ),
  },
];

/** The path draws itself while you scroll, and a small planet travels along it. */
function HowItWorks() {
  const ref = useRef<HTMLOListElement>(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start 75%", "end 60%"] });
  const progress = useSpring(scrollYProgress, { stiffness: 120, damping: 26 });
  const top = useTransform(progress, (v) => `${Math.max(0, Math.min(1, v)) * 100}%`);
  return (
    <section className="py-10">
      <h2 className="mb-10 max-w-3xl text-4xl font-semibold sm:text-5xl">Four steps from where you are to the job you want</h2>
      <ol ref={ref} className="relative space-y-6 pl-11 sm:pl-16">
        <li aria-hidden role="presentation" className="bg-line absolute top-0 bottom-0 left-3.5 w-[3px] rounded-full sm:left-5">
          <motion.span style={{ scaleY: progress }} className="from-solar via-infrared to-violet absolute inset-0 origin-top rounded-full bg-linear-to-b shadow-[0_0_18px_var(--color-infrared)]" />
          <motion.span style={{ top }} className="from-solar to-infrared absolute left-1/2 size-6 -translate-x-1/2 -translate-y-1/2 rounded-full bg-linear-to-br shadow-[0_0_26px_4px_var(--color-molten)]" />
        </li>
        {STEPS.map((step) => (
          <li key={step.title}>
            <Panel className="grid items-center gap-x-10 gap-y-6 !p-6 sm:!p-8 lg:grid-cols-[1.1fr_1fr]">
              <div>
                <h3 className="text-2xl font-semibold sm:text-3xl">{step.title}</h3>
                <p className="text-muted mt-2.5 max-w-md text-lg">{step.text}</p>
              </div>
              {step.demo}
            </Panel>
          </li>
        ))}
      </ol>
    </section>
  );
}

function Employers() {
  const { data } = useData<CompanyCard[]>("/companies?hiring=true");
  const { data: status } = useData<DataStatus>("/jobs/status");
  const names = data?.filter((c) => !c.is_demo && c.origin === "curated") ?? [];
  if (names.length < 5 || status?.mode !== "live") return null;
  const row = (hidden: boolean) => (
    <ul className="flex shrink-0 gap-3 pr-3" aria-hidden={hidden || undefined}>
      {names.map((c) => (
        <li key={c.slug}>
          <Link href={`/companies/${c.slug}`} tabIndex={hidden ? -1 : undefined} className="border-line bg-surface/70 hover:border-solar/70 flex items-center gap-3 rounded-2xl border py-2 pr-5 pl-2 transition-colors">
            <CompanyTile name={c.name} size="sm" />
            <span className="font-medium whitespace-nowrap">{c.name}</span>
            <span className="text-muted text-sm whitespace-nowrap">{plural(c.open_jobs, "job")}</span>
          </Link>
        </li>
      ))}
    </ul>
  );
  return (
    <section className="py-4">
      <h2 className="mb-5 text-2xl font-semibold">Hiring right now, straight from their own job boards</h2>
      <div className="marquee -mx-4 overflow-hidden sm:-mx-8">
        <div className="flex w-max">
          {row(false)}
          {row(true)}
        </div>
      </div>
    </section>
  );
}

const QUESTIONS = [
  ["Are these real vacancies?", "Yes. They are read from the employers' own public job boards and from Remotive. Each one shows when it was last checked and links to the original. Demonstration listings are always labelled."],
  ["Does a high score mean that I will get the job?", "No. It shows how well your profile fits what the listing asks for. Many other things decide who is hired, so apply wherever you are interested."],
  ["Is my resume needed?", "No. You can add one later to find skills faster. It stays private, nothing is added without your confirmation, and you can delete it at any time."],
  ["What does it cost?", "Nothing. There is no payment anywhere in the product."],
] as const;

function Questions() {
  return (
    <section className="py-8">
      <h2 className="mb-5 text-3xl font-semibold">Good to know</h2>
      <div className="space-y-3">
        {QUESTIONS.map(([q, a]) => (
          <Disclosure key={q} title={q}>
            <p className="text-muted max-w-2xl">{a}</p>
          </Disclosure>
        ))}
      </div>
    </section>
  );
}

/** Where someone is on the way, as stations on one line. */
function Stations({ data }: { data: Dashboard }) {
  const stations = [
    { name: "Profile", done: true, href: "/profile" },
    { name: "Save a job", done: data.saved > 0, href: "/match" },
    { name: "Learning plan", done: Boolean(data.plan), href: "/learn" },
    { name: "Skill check", done: data.checks > 0, href: data.plan?.current ? `/learn/${data.plan.current.skill}` : "/learn" },
    { name: "Interview", done: data.interviews.length > 0, href: "/interviews" },
    { name: "Apply", done: data.applications > 0, href: "/bookmarks?tab=applications" },
  ];
  const count = stations.filter((s) => s.done).length;
  if (count === stations.length) return null;
  const next = stations.find((s) => !s.done);
  return (
    <Panel aria-label="Your first steps">
      <div className="flex items-baseline justify-between gap-4">
        <h2 className="text-xl font-semibold">Your first steps</h2>
        <span className="text-muted text-sm">
          {count} of {stations.length} done
        </span>
      </div>
      <ol className="-mx-5 -mb-2 flex overflow-x-auto px-2 pt-5 pb-2 [&>li]:min-w-27">
        {stations.map((s, i) => (
          <li key={s.name} className="relative flex-1 text-center">
            {i > 0 && (
              <span aria-hidden className="bg-line absolute top-5 right-[calc(50%+1.6rem)] left-[calc(-50%+1.6rem)] h-[3px] overflow-hidden rounded-full">
                {s.done && <span className="station-line from-solar to-infrared block size-full bg-linear-to-r shadow-[0_0_12px_var(--color-molten)]" style={{ animationDelay: `${0.3 + i * 0.18}s` }} />}
              </span>
            )}
            <Link href={s.href} className="group relative inline-flex flex-col items-center gap-2">
              <span
                className={clsx(
                  "grid size-11 place-items-center rounded-full border-2 transition duration-300 group-hover:scale-110",
                  s.done ? "border-solar bg-solar text-void shadow-[0_0_24px_-2px_var(--color-molten)]" : s === next ? "border-violet bg-raised next-station" : "border-line bg-raised text-muted",
                )}
              >
                {s.done ? <Check className="size-5" aria-hidden /> : <span className="font-display font-semibold">{i + 1}</span>}
              </span>
              <span className={clsx("text-sm", s.done || s === next ? "font-medium" : "text-muted")}>
                {s.name}
                {s.done && <span className="sr-only"> (done)</span>}
              </span>
            </Link>
          </li>
        ))}
      </ol>
    </Panel>
  );
}

function Journey({ data }: { data: Dashboard }) {
  const next = data.next_action;
  return (
    <div className="space-y-5">
      <Neon className="neon-live flex flex-wrap items-center gap-x-8 gap-y-5 p-6 sm:p-8">
        <div className="min-w-64 flex-1">
          <h2 className="text-solar text-lg font-semibold">Continue your career journey</h2>
          <p className="font-display mt-1.5 text-2xl font-semibold sm:text-3xl">{next.title}</p>
          <p className="text-muted mt-2 max-w-2xl">{next.detail}</p>
        </div>
        <LinkButton href={next.link} size="lg">
          {next.button} <ArrowRight className="size-5" aria-hidden />
        </LinkButton>
      </Neon>

      <Stations data={data} />
      <div className="grid gap-5 xl:grid-cols-[1.55fr_1fr]">
        <Panel>
          <div className="mb-3 flex items-baseline justify-between gap-3">
            <h2 className="text-xl font-semibold">Recommended for you</h2>
            <Link href="/match" className="text-solar text-sm font-medium hover:underline">
              All {data.match_counts.accessible + data.match_counts.target + data.match_counts.reach} matches
            </Link>
          </div>
          {data.picks.length ? (
            <ul className="divide-line/70 divide-y" data-stagger>
              {data.picks.map(({ job, match }) => (
                <li key={job.id}>
                  <Link href={`/jobs/${job.id}`} className="hover:from-infrared/20 group -mx-2 flex items-center gap-3.5 rounded-xl from-transparent to-transparent px-2 py-3 transition-[padding,background] duration-300 hover:bg-linear-to-r hover:pl-4">
                    <CompanyTile name={job.company.name} />
                    <span className="min-w-0 flex-1">
                      <span className="line-clamp-1 font-medium">{job.title}</span>
                      <span className="text-muted line-clamp-1 text-sm">{job.company.name}</span>
                    </span>
                    <span className="hidden sm:block">
                      <ReadinessBadge readiness={match.readiness} />
                    </span>
                    <Ring value={match.score} size={46} label="Profile compatibility" />
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-muted py-4">No open jobs match your role and country yet. New listings are read several times a day.</p>
          )}
          {data.picks.length > 0 && (
            <p className="text-muted mt-2 text-sm">
              A balanced mix: {READINESS.accessible.name}, {READINESS.target.name} and {READINESS.reach.name}. Scores show fit with the listing, not your chance of being hired.
            </p>
          )}
        </Panel>

        <div className="space-y-5">
          <Panel>
            <h2 className="text-xl font-semibold">Career readiness</h2>
            {data.readiness.coverage === null ? (
              <p className="text-muted mt-2">Save a job to compare your skills with what it needs.</p>
            ) : (
              <>
                <div className="mt-3 flex items-center gap-4">
                  <Ring value={data.readiness.coverage} size={76} label="Needed skills covered" />
                  <p className="text-muted text-sm">
                    You cover <strong className="text-soft">{data.readiness.covered}</strong> of {data.readiness.covered + data.readiness.to_learn} skills needed by{" "}
                    {data.readiness.basis === "selected" ? plural(data.readiness.jobs, "job you saved", "jobs you saved") : data.readiness.jobs ? `your ${plural(data.readiness.jobs, "closest match", "closest matches")}` : "your target role"}.
                  </p>
                </div>
                {data.readiness.top_gaps.length > 0 && (
                  <ul className="mt-4 flex flex-wrap gap-2" aria-label="Most useful skills to learn next">
                    {data.readiness.top_gaps.map((g) => (
                      <li key={g.skill}>
                        <Link href={`/learn/${g.skill}`} title={g.why} className="border-coral/45 bg-coral/10 hover:border-coral inline-flex min-h-9 items-center rounded-full border px-3.5 text-sm">
                          {g.name}
                        </Link>
                      </li>
                    ))}
                  </ul>
                )}
                <Link href="/learn/gaps" className="text-solar mt-4 inline-block text-sm font-medium hover:underline">
                  See my skill gaps
                </Link>
              </>
            )}
          </Panel>

          {data.plan && (
            <Panel>
              <h2 className="text-xl font-semibold">Today</h2>
              <ProgressBar value={data.plan.progress} label="Learning plan progress" className="mt-3" />
              <p className="text-muted mt-2 text-sm">
                {data.plan.lessons_done} of {data.plan.lessons_total} plan steps done
              </p>
              {data.today.length ? (
                <ul className="mt-3 space-y-2">
                  {data.today.map((t) => (
                    <li key={t.id} className="flex items-center gap-3">
                      <Check className={`size-4.5 shrink-0 ${t.status === "done" ? "text-solar" : "text-line"}`} aria-hidden />
                      <Link href={t.skill ? `/learn/${t.skill}` : t.kind === "interview" ? "/interviews" : "/learn/planner"} className="min-w-0 flex-1 truncate hover:underline">
                        {t.title}
                        {t.status === "done" && <span className="sr-only"> (done)</span>}
                      </Link>
                      <span className="text-muted text-sm">{minutesText(t.minutes)}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-muted mt-3 text-sm">Nothing planned today. Enjoy the break, or get ahead.</p>
              )}
            </Panel>
          )}

          {data.interviews.length > 0 && (
            <Panel>
              <h2 className="text-xl font-semibold">Recent interviews</h2>
              <ul className="mt-2">
                {data.interviews.slice(0, 3).map((i) => (
                  <li key={i.id}>
                    <Link href={`/interviews/${i.id}/report`} className="hover:bg-raised/60 -mx-2 flex items-center justify-between rounded-xl px-2 py-2.5">
                      <span>
                        <span className="block font-medium capitalize">{i.mode}</span>
                        <span className="text-muted text-sm">{timeAgo(i.at)}</span>
                      </span>
                      <span className="font-display text-lg font-semibold">{i.score}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            </Panel>
          )}
        </div>
      </div>
    </div>
  );
}

export default function Home() {
  const { data: me, error, reload } = useData<Me | null>("/auth/me");
  const { data: dashboard, error: dashboardError, reload: reloadDashboard } = useData<Dashboard>(me?.onboarded ? "/dashboard" : null);
  const member = Boolean(me?.onboarded);
  return (
    <div className="space-y-6">
      <Hero small={member} />
      {error && me === undefined ? (
        <ErrorState message={error.message} retry={reload} />
      ) : member ? (
        dashboard ? (
          <Journey data={dashboard} />
        ) : dashboardError ? (
          <ErrorState message={dashboardError.message} retry={reloadDashboard} />
        ) : (
          <Loading />
        )
      ) : (
        <QuickStart me={me ?? null} />
      )}
      {!member && <LiveNumbers />}
      <Features />
      {!member && (
        <>
          <HowItWorks />
          <Employers />
          <Questions />
        </>
      )}
    </div>
  );
}
