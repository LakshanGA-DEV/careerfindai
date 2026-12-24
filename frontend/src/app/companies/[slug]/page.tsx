"use client";

import { Bookmark, BookmarkCheck, ExternalLink, Mic } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Badge, Button, buttonClass, ErrorState, LinkButton, Loading, Panel, Ring } from "@/components/ui/basics";
import { useToast } from "@/components/ui/overlay";
import { CompanyTile, FreshnessBadge, READINESS } from "@/features/jobs";
import { api, errorText } from "@/lib/api";
import { experienceText, placeText, plural, shortDate, timeAgo } from "@/lib/format";
import type { CompanyDetail, Me } from "@/lib/types";
import { refresh, useData } from "@/lib/use-data";

const MODE: Record<string, string> = { coding: "coding", "online-assessment": "coding", behavioural: "behavioural", managerial: "behavioural", recruiter: "behavioural", "system-design": "technical", technical: "technical", project: "project" };

function Demand({ company }: { company: CompanyDetail }) {
  const most = Math.max(1, ...company.technology.map((t) => t.required + t.preferred));
  return (
    <Panel>
      <h2 className="text-xl font-semibold">What its open jobs ask for</h2>
      <p className="text-muted mt-1 text-sm">Counted from {plural(company.open_jobs, "current listing")}.</p>
      <ul className="mt-4 space-y-3">
        {company.technology.slice(0, 10).map((t) => (
          <li key={t.skill}>
            <div className="mb-1 flex justify-between gap-3 text-[15px]">
              <Link href={`/learn/${t.skill}`} className="hover:underline">
                {t.name}
              </Link>
              <span className="text-muted text-sm">
                {t.required} required, {t.preferred} preferred
              </span>
            </div>
            <div className="bg-line/60 flex h-2 overflow-hidden rounded-full" aria-hidden>
              <span className="from-solar to-molten bg-linear-to-r" style={{ width: `${(100 * t.required) / most}%` }} />
              <span className="bg-violet/70" style={{ width: `${(100 * t.preferred) / most}%` }} />
            </div>
          </li>
        ))}
      </ul>
      <p className="text-muted mt-4 flex gap-5 text-sm" aria-hidden>
        <span className="flex items-center gap-2">
          <span className="bg-molten size-2.5 rounded-full" /> Required
        </span>
        <span className="flex items-center gap-2">
          <span className="bg-violet size-2.5 rounded-full" /> Preferred
        </span>
      </p>
    </Panel>
  );
}

function HiringProcess({ company }: { company: CompanyDetail }) {
  const { verified, common_practice: common } = company.hiring_process;
  const stages = verified.length ? verified : common;
  const source = verified[0];
  return (
    <Panel>
      <h2 className="text-xl font-semibold">Hiring process</h2>
      {source ? (
        <p className="text-muted mt-1 text-sm">
          Published by {company.name} for: {source.applies_to}. Read on {shortDate(source.verified_at)}.{" "}
          <a href={source.source_url} target="_blank" rel="noreferrer" className="text-solar underline decoration-solar/45 underline-offset-3 transition hover:decoration-solar">
            Official page <ExternalLink className="inline size-3.5" aria-hidden />
          </a>
        </p>
      ) : (
        <p className="border-molten/45 bg-molten/8 mt-2 rounded-xl border px-3.5 py-2.5 text-sm">We have not found an official description from {company.name}. These steps are common in the industry and may differ.</p>
      )}
      <ol className="mt-4 space-y-4">
        {stages.map((s, i) => (
          <li key={s.title} className="flex gap-4">
            <span className="border-violet/60 font-display grid size-8 shrink-0 place-items-center rounded-full border text-sm font-semibold">{i + 1}</span>
            <div className="min-w-0 flex-1">
              <h3 className="font-semibold">{s.title}</h3>
              <p className="text-muted text-[15px]">{s.summary}</p>
              {MODE[s.stage] && (
                <Link href={`/interviews?company=${company.slug}&mode=${MODE[s.stage]}&stage=${s.stage}`} className="text-solar mt-1 inline-flex min-h-8 items-center text-sm font-medium hover:underline">
                  Practise this stage
                </Link>
              )}
            </div>
          </li>
        ))}
      </ol>
      <p className="text-muted mt-4 text-sm">Practice questions are our own simulations. They are not questions from {company.name}.</p>
    </Panel>
  );
}

export default function CompanyPage() {
  const { slug } = useParams<{ slug: string }>();
  const { data: company, error, reload } = useData<CompanyDetail>(`/companies/${slug}`);
  const { data: me } = useData<Me | null>("/auth/me");
  const toast = useToast();
  if (error && !company) return <ErrorState message={error.message} retry={reload} />;
  if (!company) return <Loading />;
  const toggle = async () => {
    try {
      await api(`/companies/${slug}/saved`, { method: company.saved ? "DELETE" : "PUT" });
      await refresh(`/companies/${slug}`, "/companies?");
      toast(company.saved ? "Company removed from your bookmarks." : "Company saved to your bookmarks.");
    } catch (e) {
      toast(errorText(e), "bad");
    }
  };
  return (
    <div className="space-y-6">
      <header>
        <div className="flex items-start gap-4">
          <CompanyTile name={company.name} size="lg" />
          <div className="min-w-0 flex-1">
            <h1 className="text-3xl font-semibold sm:text-4xl">{company.name}</h1>
            <p className="text-muted mt-1">{[company.industry, company.headquarters].filter(Boolean).join(", ")}</p>
          </div>
          {company.fit && <Ring value={company.fit.score} size={72} label="Best compatibility with an open job" />}
        </div>
        <p className="mt-4 max-w-3xl text-lg">{company.description || "This company was found through a job listing. No further details have been added, so nothing is assumed."}</p>
        <div className="mt-4 flex flex-wrap gap-2">
          {company.is_demo && <Badge tone="bad">Demo company, not real</Badge>}
          {company.categories.map((c) => (
            <Badge key={c.key} tone="violet">
              {c.name}
            </Badge>
          ))}
          {company.tech_areas.map((t) => (
            <Badge key={t}>{t}</Badge>
          ))}
        </div>
        <div className="mt-5 flex flex-wrap gap-2.5">
          <LinkButton href={`/interviews?company=${company.slug}`}>
            <Mic className="size-4.5" aria-hidden /> Practise an interview
          </LinkButton>
          {company.careers_url && (
            <a href={company.careers_url} target="_blank" rel="noreferrer" className={buttonClass("outline", "md")}>
              Official careers page <ExternalLink className="size-4" aria-hidden />
            </a>
          )}
          {me && (
            <Button look="quiet" onClick={toggle} aria-pressed={company.saved}>
              {company.saved ? <BookmarkCheck className="text-solar size-4.5" aria-hidden /> : <Bookmark className="size-4.5" aria-hidden />} {company.saved ? "Saved" : "Save company"}
            </Button>
          )}
        </div>
      </header>
      <div className="grid items-start gap-6 xl:grid-cols-2">
        <Panel className="xl:row-span-2">
          <h2 className="text-xl font-semibold">Open jobs</h2>
          {company.source ? (
            <p className="text-muted mt-1 text-sm">
              Read from {company.source.provider}, last update {timeAgo(company.source.last_success_at)}.{company.source.last_error && " The latest attempt failed, so this may be out of date."}
            </p>
          ) : (
            <p className="text-muted mt-1 text-sm">{company.open_jobs ? "Found through a public job feed." : `No public job feed is connected for ${company.name}. Its careers page has the current openings.`}</p>
          )}
          {company.jobs.length ? (
            <ul className="divide-line/60 mt-3 max-h-[46rem] divide-y overflow-auto">
              {company.jobs.map(({ job, score, readiness }) => (
                <li key={job.id}>
                  <Link href={`/jobs/${job.id}`} className="hover:bg-raised/60 flex items-center gap-4 rounded-xl px-2 py-3">
                    <span className="min-w-0 flex-1">
                      <span className="block font-medium">{job.title}</span>
                      <span className="text-muted block text-sm">
                        {placeText(job)}, {experienceText(job).toLowerCase()}
                      </span>
                      <span className="mt-1.5 flex flex-wrap gap-2">
                        {readiness && <Badge tone={READINESS[readiness].tone}>{READINESS[readiness].name}</Badge>}
                        <FreshnessBadge job={job} />
                      </span>
                    </span>
                    {score !== null && <Ring value={score} size={48} label="Profile compatibility" />}
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            company.source && <p className="mt-4">No technical jobs are open right now.</p>
          )}
        </Panel>
        {company.technology.length > 0 && <Demand company={company} />}
        <HiringProcess company={company} />
      </div>
      <p className="text-muted text-sm">
        {company.origin === "curated" ? (
          <>
            Company details come from its{" "}
            <a href={company.source_url} target="_blank" rel="noreferrer" className="hover:text-soft underline">
              own website
            </a>
            . Careers page {company.verified_at ? `last answered ${timeAgo(company.verified_at)}` : "not checked automatically yet"}.
          </>
        ) : (
          "Only the name comes from the job feed."
        )}
      </p>
    </div>
  );
}
