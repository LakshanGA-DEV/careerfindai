"use client";

import { ArrowRight, AudioLines, Check, Crown, GraduationCap, Sparkle, type LucideIcon } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import heroArt from "../../public/art/hero.webp";
import { Badge, ErrorState, LinkButton, Loading, Neon, Panel, ProgressBar, Ring, type Tone } from "@/components/ui/basics";
import { CompanyTile, READINESS, ReadinessBadge } from "@/features/jobs";
import { QuickStart } from "@/features/quick-start";
import { minutesText, plural, timeAgo } from "@/lib/format";
import type { Dashboard, Me } from "@/lib/types";
import { useData } from "@/lib/use-data";

function Hero({ small }: { small?: boolean }) {
  return (
    <section className={`stars relative isolate overflow-hidden ${small ? "min-h-56 sm:min-h-64" : "min-h-72 sm:min-h-[21rem]"}`}>
      <Image src={heroArt} alt="A person sitting on a mountain ledge, looking towards a glowing planet on the horizon" priority sizes="(min-width: 1024px) 50rem, 100vw" className="hero-art absolute inset-y-0 right-0 -z-10 h-full w-full object-cover object-[70%_40%] opacity-45 sm:w-[68%] sm:opacity-100" />
      <div className={`max-w-2xl px-1 ${small ? "py-6 sm:py-9" : "py-8 sm:py-10"}`}>
        <Badge tone="solar" className="bg-void/60 px-4 py-1.5 text-sm">
          <Sparkle className="size-3.5" aria-hidden /> Career prep platform
        </Badge>
        <h1 className={`mt-5 leading-[1.06] font-semibold -skew-x-6 ${small ? "text-4xl sm:text-5xl" : "text-[2.6rem] sm:text-6xl"}`}>
          From Your Skills <br className="hidden sm:block" />
          to Your{" "}
          <span className="from-solar to-molten decoration-molten bg-linear-to-r bg-clip-text whitespace-nowrap text-transparent underline decoration-4 underline-offset-[0.16em]">Dream Job</span>
        </h1>
        {!small && <p className="mt-6 max-w-md text-lg text-pretty">Find the right companies, learn the exact skills, and practise like a real interview, all in one place.</p>}
      </div>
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
        <Link key={f.href} href={f.href} className="group rounded-2xl">
          <Neon tone={f.tone} className="h-full p-5 transition group-hover:-translate-y-0.5">
            <h2 className="flex items-center gap-3 text-lg font-semibold">
              <f.icon className={`size-8 ${f.color}`} aria-hidden /> {f.title}
            </h2>
            <p className="text-muted mt-2.5">{f.text}</p>
          </Neon>
        </Link>
      ))}
    </div>
  );
}

function Journey({ data }: { data: Dashboard }) {
  const next = data.next_action;
  return (
    <div className="space-y-5">
      <Neon className="flex flex-wrap items-center gap-x-8 gap-y-5 p-6 sm:p-7">
        <div className="min-w-64 flex-1">
          <h2 className="text-solar text-lg font-semibold">Continue your career journey</h2>
          <p className="font-display mt-1.5 text-2xl font-semibold sm:text-3xl">{next.title}</p>
          <p className="text-muted mt-2 max-w-2xl">{next.detail}</p>
        </div>
        <LinkButton href={next.link} size="lg">
          {next.button} <ArrowRight className="size-5" aria-hidden />
        </LinkButton>
      </Neon>

      <div className="grid gap-5 xl:grid-cols-[1.55fr_1fr]">
        <Panel>
          <div className="mb-3 flex items-baseline justify-between gap-3">
            <h2 className="text-xl font-semibold">Recommended for you</h2>
            <Link href="/match" className="text-solar text-sm font-medium hover:underline">
              All {data.match_counts.accessible + data.match_counts.target + data.match_counts.reach} matches
            </Link>
          </div>
          {data.picks.length ? (
            <ul className="divide-line/70 divide-y">
              {data.picks.map(({ job, match }) => (
                <li key={job.id}>
                  <Link href={`/jobs/${job.id}`} className="hover:bg-raised/60 -mx-2 flex items-center gap-3.5 rounded-xl px-2 py-3">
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
          {data.picks.length > 0 && <p className="text-muted mt-2 text-sm">A balanced mix: {READINESS.accessible.name}, {READINESS.target.name} and {READINESS.reach.name}. Scores show fit with the listing, not your chance of being hired.</p>}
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
                    You cover <strong className="text-soft">{data.readiness.covered}</strong> of {data.readiness.covered + data.readiness.to_learn} skills needed by {data.readiness.basis === "selected" ? plural(data.readiness.jobs, "job you saved", "jobs you saved") : data.readiness.jobs ? `your ${plural(data.readiness.jobs, "closest match", "closest matches")}` : "your target role"}.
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
      <Features />
    </div>
  );
}
