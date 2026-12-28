"use client";

import { CircleCheck, CircleHelp, CircleX, ExternalLink, FileSearch, ListPlus, Mic, RefreshCw } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { Badge, Button, buttonClass, Disclosure, ErrorState, LinkButton, Loading, Neon, Panel, ProgressBar, Ring, StructuredText } from "@/components/ui/basics";

import { useToast } from "@/components/ui/overlay";
import { EffortTable } from "@/features/effort";
import { RaiseScore } from "@/features/what-if";
import { CompanyTile, FreshnessBadge, READINESS, ReadinessBadge, SaveButton, seniorityName } from "@/features/jobs";
import { api, errorText } from "@/lib/api";
import { capital, experienceText, placeText, salaryKind, salaryText, shortDate, timeAgo } from "@/lib/format";
import type { JobDetail, MatchDetail, Me, SkillVerdict } from "@/lib/types";
import { refresh, setData, useData } from "@/lib/use-data";

const DIMENSIONS: Record<string, string> = { technical: "Skills", experience: "Experience", role: "Role", evidence: "Proof of skills", preferences: "Your preferences" };
const CHECK_ICON = { pass: CircleCheck, check: CircleHelp, fail: CircleX };
const CHECK_COLOR = { pass: "text-solar", check: "text-molten", fail: "text-infrared" };
const STATUS: Record<SkillVerdict["status"], { label: string; color: string }> = {
  met: { label: "You have this", color: "text-solar" },
  improve: { label: "Strengthen", color: "text-[#ffa873]" },
  related: { label: "Head start", color: "text-[#dfa0ff]" },
  missing: { label: "To learn", color: "text-[#ff8fa3]" },
};

function SkillLine({ item, evidence }: { item: SkillVerdict; evidence?: string }) {
  const status = STATUS[item.status];
  const note = item.verified ? (item.level ? "Confirmed by a check" : "Your last check did not show this yet") : item.inferred_from ? `Assumed from ${item.inferred_from}` : item.status === "met" || item.status === "improve" ? (item.evidence ? "Backed by your work" : "Your own rating") : "";
  return (
    <li className="py-2.5">
      <div className="flex items-baseline justify-between gap-4">
        <span className="font-medium">{item.name}</span>
        <span className={`shrink-0 text-sm font-medium ${status.color}`}>{status.label}</span>
      </div>
      {(note || evidence) && (
        <p className="text-muted mt-0.5 text-sm">
          {note}
          {note && evidence && ". "}
          {evidence && <>The listing says: &ldquo;{evidence.length > 130 ? `${evidence.slice(0, 130)}...` : evidence}&rdquo;</>}
        </p>
      )}
    </li>
  );
}

function MatchSection({ job, detail }: { job: JobDetail; detail: MatchDetail }) {
  const { match } = detail;
  const quotes = new Map(job.requirements.map((r) => [r.skill, r.evidence]));
  return (
    <>
      <Neon tone={match.readiness === "accessible" ? "solar" : match.readiness === "target" ? "coral" : "violet"} className="p-5 sm:p-6">
        <div className="flex flex-wrap items-center gap-5">
          <Ring value={match.score} size={92} label="Profile compatibility" />
          <div className="min-w-56 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-2xl font-semibold">How you match</h2>
              <ReadinessBadge readiness={match.readiness} />
            </div>
            <p className="mt-1.5">{match.readiness_reason}</p>
            {match.confidence === "low" && <p className="text-muted mt-1 text-sm">Low confidence: this listing gives little detail to compare.</p>}
          </div>
        </div>
        {match.checks.length > 0 && (
          <ul className="border-line/70 mt-5 space-y-2 border-t pt-4" aria-label="Eligibility">
            {match.checks.map((c) => {
              const Icon = CHECK_ICON[c.status];
              return (
                <li key={c.check} className="flex gap-3">
                  <Icon className={`mt-0.5 size-5 shrink-0 ${CHECK_COLOR[c.status]}`} aria-hidden />
                  <span>
                    <strong className="font-medium">{c.check}.</strong> {c.detail}
                  </span>
                </li>
              );
            })}
          </ul>
        )}
      </Neon>

      <Panel>
        <h2 className="text-xl font-semibold">Required skills</h2>
        <p className="text-muted mt-1 text-sm">{match.skills.coverage === null ? "The listing does not name required skills clearly." : `You cover ${match.skills.coverage} percent. This role usually needs ${match.skills.needed_level.toLowerCase()} level.`}</p>
        <ul className="divide-line/60 mt-2 divide-y">
          {match.skills.required.map((item) => (
            <SkillLine key={item.name} item={item} evidence={quotes.get(item.skill)} />
          ))}
        </ul>
        {match.skills.preferred.length > 0 && (
          <details className="mt-3">
            <summary className="text-solar min-h-11 py-2 font-medium">Preferred skills ({match.skills.preferred.length}), helpful but not required</summary>
            <ul className="divide-line/60 divide-y">
              {match.skills.preferred.map((item) => (
                <SkillLine key={item.name} item={item} evidence={quotes.get(item.skill)} />
              ))}
            </ul>
          </details>
        )}
      </Panel>

      <RaiseScore match={match} boosts={detail.boosts} />

      <Disclosure title="How this score is calculated" hint={`${match.score} of 100`}>
        <ul className="space-y-3.5">
          {match.dimensions.map((d) => (
            <li key={d.key}>
              <div className="mb-1.5 flex justify-between gap-3 text-sm">
                <span className="font-medium">{DIMENSIONS[d.key]}</span>
                <span className="text-muted">{d.score === null ? "No data, so not counted" : `${d.score} of 100, counts for ${d.effective_weight}%`}</span>
              </div>
              {d.score !== null && <ProgressBar value={d.score} label={DIMENSIONS[d.key] ?? d.key} />}
            </li>
          ))}
        </ul>
        <ul className="text-muted mt-4 list-disc space-y-1 pl-5 text-sm">
          {[match.experience.summary, match.role_note, match.evidence_note, ...match.preference_notes].map((note) => (
            <li key={note}>{note}</li>
          ))}
          <li>The score compares your profile with this text. It is not a chance of being hired.</li>
        </ul>
      </Disclosure>

      <Disclosure title="Preparation effort" hint={`About ${detail.effort.low}-${detail.effort.high} hours`}>
        <EffortTable effort={detail.effort} />
      </Disclosure>
    </>
  );
}

function SourcePanel({ job, path }: { job: JobDetail; path: string }) {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const check = async () => {
    setBusy(true);
    try {
      const result = await api<{ checked: boolean; message: string; job?: JobDetail }>(`/jobs/${job.id}/verify`, { method: "POST" });
      if (result.job) setData(path, result.job);
      setMessage(result.message);
    } catch (error) {
      setMessage(errorText(error));
    }
    setBusy(false);
  };
  return (
    <Panel>
      <h2 className="text-lg font-semibold">Source</h2>
      <dl className="mt-3 space-y-2.5 text-sm [&_dt]:text-muted">
        <div className="flex justify-between gap-3">
          <dt>Read from</dt>
          <dd className="text-right">
            {job.source.provider}
            {job.source.kind === "official" && ", employer's own board"}
          </dd>
        </div>
        <div className="flex justify-between gap-3">
          <dt>Published</dt>
          <dd>{job.published_at ? shortDate(job.published_at) : "Not stated"}</dd>
        </div>
        <div className="flex justify-between gap-3">
          <dt>Retrieved</dt>
          <dd>{timeAgo(job.source.retrieved_at)}</dd>
        </div>
        <div className="flex justify-between gap-3">
          <dt>Last checked</dt>
          <dd>{timeAgo(job.source.verified_at)}</dd>
        </div>
      </dl>
      <a href={job.source.url} target="_blank" rel="noreferrer" className="text-solar mt-3 inline-flex items-center gap-1.5 text-sm break-all hover:underline">
        Original listing <ExternalLink className="size-3.5 shrink-0" aria-hidden />
      </a>
      {job.source.attribution && <p className="text-muted mt-2 text-sm">{job.source.attribution}</p>}
      {job.freshness !== "demo" && (
        <Button look="outline" size="sm" className="mt-4 w-full" busy={busy} onClick={check}>
          {!busy && <RefreshCw className="size-4" aria-hidden />} Check if still open
        </Button>
      )}
      <p role="status" className="mt-2 text-sm empty:hidden">
        {message}
      </p>
    </Panel>
  );
}

function TrackButton({ job, detail }: { job: JobDetail; detail?: MatchDetail }) {
  const toast = useToast();
  if (!detail) return null;
  if (detail.application)
    return (
      <LinkButton look="outline" href="/bookmarks?tab=applications">
        <ListPlus className="size-4.5" aria-hidden /> {capital(detail.application.status)}
      </LinkButton>
    );
  const track = async () => {
    try {
      await api("/applications", { body: { job_id: job.id, status: "applied" } });
      toast("Added to your applications. You can change the status in Bookmarks.");
      void refresh(`/jobs/${job.id}/match`, "/applications", "/dashboard");
    } catch (error) {
      toast(errorText(error), "bad");
    }
  };
  return (
    <Button look="outline" onClick={track}>
      <ListPlus className="size-4.5" aria-hidden /> I applied
    </Button>
  );
}

export default function JobPage() {
  const { id } = useParams<{ id: string }>();
  const path = `/jobs/${id}`;
  const { data: job, error, reload } = useData<JobDetail>(path);
  const { data: me } = useData<Me | null>("/auth/me");
  const { data: detail, error: detailError, reload: reloadDetail } = useData<MatchDetail>(me?.onboarded ? `${path}/match` : null);
  if (error && !job) return <ErrorState message={error.message} retry={reload} />;
  if (!job) return <Loading />;
  const closed = job.freshness === "expired";
  return (
    <div className="grid gap-6 xl:grid-cols-[1fr_20rem]">
      <div className="min-w-0 space-y-5">
        <header>
          <div className="flex items-start gap-4">
            <CompanyTile name={job.company.name} size="lg" />
            <div className="min-w-0">
              <h1 className="text-3xl leading-tight font-semibold sm:text-4xl">{job.title}</h1>
              <p className="mt-1.5 text-lg">
                <Link href={`/companies/${job.company.slug}`} className="text-solar underline decoration-solar/45 underline-offset-3 transition hover:decoration-solar">
                  {job.company.name}
                </Link>
              </p>
            </div>
          </div>
          <div className="mt-4 flex flex-wrap gap-2">
            <FreshnessBadge job={job} />
            <Badge>{placeText(job)}</Badge>
            {job.arrangement !== "unspecified" && <Badge>{capital(job.arrangement)}</Badge>}
            <Badge>{experienceText(job)}</Badge>
            <Badge>{seniorityName(job.seniority)}</Badge>
            {job.employment_type && <Badge>{job.employment_type}</Badge>}
            {job.company.categories.map((c) => (
              <Badge key={c} tone="violet">
                {c}
              </Badge>
            ))}
          </div>
          {job.salary && (
            <p className="mt-4">
              <strong className="font-display text-lg font-semibold">{salaryText(job.salary)}</strong>
              <span className="text-muted block text-sm">{salaryKind(job.salary.kind)}</span>
            </p>
          )}
          <div className="mt-5 flex flex-wrap gap-2.5">
            {closed ? (
              <LinkButton href={`/match?role=${job.role}`}>See similar open jobs</LinkButton>
            ) : (
              <a href={job.apply_url} target="_blank" rel="noreferrer" className={buttonClass("cta", "md")}>
                {job.freshness === "demo" ? "Open example link" : "View and apply at the source"} <ExternalLink className="size-4.5" aria-hidden />
              </a>
            )}
            <SaveButton key={String(detail?.saved)} jobId={job.id} saved={detail?.saved ?? false} label />
            <TrackButton job={job} detail={detail} />
          </div>
          {closed && <p className="border-infrared/45 bg-infrared/8 mt-4 rounded-2xl border px-4 py-3">This listing is no longer open at the source. It is kept for your records.</p>}
          {job.freshness === "demo" && <p className="border-infrared/45 bg-infrared/8 mt-4 rounded-2xl border px-4 py-3">This is demonstration data, not a real vacancy.</p>}
        </header>

        {me?.onboarded ? (
          detail ? (
            <MatchSection job={job} detail={detail} />
          ) : detailError ? (
            <ErrorState message={detailError.message} retry={reloadDetail} />
          ) : (
            <Loading rows={2} />
          )
        ) : (
          <Neon className="flex flex-wrap items-center justify-between gap-4 p-5">
            <p className="min-w-60 flex-1 text-lg">See how your skills compare with this job and what to learn first.</p>
            <LinkButton href="/">Compare my skills</LinkButton>
          </Neon>
        )}

        <Disclosure title={job.description_is_partial ? "Job description (extract)" : "Job description"} hint="From the source" open={!me?.onboarded}>
          {job.description_is_partial && <p className="text-muted mb-3">This source shares only part of the text. Open the original for the full description.</p>}
          <StructuredText text={job.description} />
        </Disclosure>
      </div>

      <aside className="space-y-5">
        <SourcePanel job={job} path={path} />
        {(job.sponsorship || job.authorisation_note) && (
          <Panel>
            <h2 className="text-lg font-semibold">Work authorisation</h2>
            <p className="mt-2 text-sm">
              {{ offered: "The listing mentions visa support.", not_offered: "The listing says visas are not sponsored.", citizens_only: "The listing mentions a citizenship or clearance requirement." }[job.sponsorship ?? ""] ??
                "The listing mentions work authorisation, but not whether visas are sponsored."}
            </p>
            <p className="text-muted mt-2 text-sm">&ldquo;{job.authorisation_note.slice(0, 220)}&rdquo;</p>
          </Panel>
        )}
        {me?.onboarded && !closed && (
          <Panel>
            <h2 className="text-lg font-semibold">Prepare for this job</h2>
            <div className="mt-3 grid gap-2">
              <LinkButton look="outline" href={`/interviews?job=${job.id}`} className="!justify-start">
                <Mic className="text-violet size-4.5" aria-hidden /> Practise an interview
              </LinkButton>
              <LinkButton look="outline" href={`/resume?job=${job.id}`} className="!justify-start">
                <FileSearch className="text-violet size-4.5" aria-hidden /> Compare my resume
              </LinkButton>
            </div>
            {detail && !detail.saved && <p className="text-muted mt-3 text-sm">Save the job to build your learning plan around it. {READINESS[detail.match.readiness].line}</p>}
          </Panel>
        )}
      </aside>
    </div>
  );
}
