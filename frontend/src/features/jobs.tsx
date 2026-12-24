"use client";

import clsx from "clsx";
import { Bookmark, BookmarkCheck, Briefcase, MapPin, RadioTower, TriangleAlert } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { sparks } from "@/components/motion/sparks";
import { Badge, Button, Ring, type BadgeTone } from "@/components/ui/basics";
import { useToast } from "@/components/ui/overlay";
import { api, errorText } from "@/lib/api";
import { capital, experienceText, placeText, plural, salaryText, timeAgo } from "@/lib/format";
import type { DataStatus, Freshness, JobCard, MatchBrief, Me, Readiness } from "@/lib/types";
import { refresh, useData } from "@/lib/use-data";

export const READINESS: Record<Readiness, { name: string; tone: BadgeTone; line: string }> = {
  accessible: { name: "Accessible", tone: "solar", line: "You already cover most of what these ask for." },
  target: { name: "Target", tone: "warn", line: "A good base, with a few gaps you can close." },
  reach: { name: "Reach", tone: "violet", line: "Longer-term goals that need real preparation." },
};

const FRESHNESS: Record<Freshness, { name: string; tone: BadgeTone; title: string }> = {
  live: { name: "Live", tone: "good", title: "Checked at the source within the last two days" },
  cached: { name: "Not checked lately", tone: "neutral", title: "Retrieved from the source earlier. Open the original to be sure." },
  expired: { name: "Closed", tone: "bad", title: "No longer open at the source" },
  demo: { name: "Demo listing", tone: "bad", title: "Not a real vacancy. For trying the product only." },
};

export function FreshnessBadge({ job }: { job: Pick<JobCard, "freshness" | "source"> }) {
  const info = FRESHNESS[job.freshness];
  return (
    <Badge tone={info.tone} title={info.title}>
      {job.freshness === "live" && <span className="bg-solar size-1.5 rounded-full" aria-hidden />}
      {info.name}
      {job.freshness !== "demo" && job.freshness !== "expired" && <span className="opacity-85">{timeAgo(job.source.verified_at)}</span>}
    </Badge>
  );
}

export function ReadinessBadge({ readiness }: { readiness: Readiness }) {
  return <Badge tone={READINESS[readiness].tone}>{READINESS[readiness].name}</Badge>;
}

const TILES = ["from-solar to-molten", "from-molten to-infrared", "from-infrared to-violet", "from-coral to-solar", "from-violet to-infrared"];

/** A lettered tile. Employers' logos are not copied. */
export function CompanyTile({ name, size = "md" }: { name: string; size?: "sm" | "md" | "lg" }) {
  const index = [...name].reduce((sum, c) => sum + c.charCodeAt(0), 0) % TILES.length;
  return (
    <span aria-hidden className={clsx("grid shrink-0 place-items-center rounded-xl bg-linear-to-br p-[1.5px]", TILES[index], size === "sm" ? "size-9" : size === "lg" ? "size-16" : "size-12")}>
      <span className={clsx("bg-surface font-display grid size-full place-items-center rounded-[10.5px] font-semibold", size === "lg" ? "text-2xl" : size === "sm" ? "text-sm" : "text-lg")}>{name.charAt(0).toUpperCase()}</span>
    </span>
  );
}

export function SaveButton({ jobId, saved, label }: { jobId: string; saved: boolean; label?: boolean }) {
  const { data: me } = useData<Me | null>("/auth/me");
  const [state, setState] = useState<{ from: boolean; to: boolean } | null>(null);
  const toast = useToast();
  const router = useRouter();
  const button = useRef<HTMLButtonElement>(null);
  const on = state && state.from === saved ? state.to : saved;
  const toggle = async () => {
    if (!me) return router.push(`/signup?next=/jobs/${jobId}`);
    setState({ from: saved, to: !on });
    if (!on) sparks(button.current);
    try {
      if (on) await api(`/saved/${jobId}`, { method: "DELETE" });
      else await api(`/saved/${jobId}`, { method: "PUT", body: { is_target: true } });
      toast(on ? "Removed from your saved jobs." : "Saved. It now shapes your skill gaps and learning plan.");
      void refresh("/saved", "/dashboard", "/skill-gaps", `/jobs/${jobId}/match`, "/matches");
    } catch (error) {
      setState(null);
      toast(errorText(error), "bad");
    }
  };
  const Icon = on ? BookmarkCheck : Bookmark;
  if (label)
    return (
      <Button ref={button} look="outline" onClick={toggle} aria-pressed={on}>
        <Icon key={String(on)} className={clsx("size-4.5", on && "pop text-solar")} aria-hidden /> {on ? "Saved" : "Save job"}
      </Button>
    );
  return (
    <button ref={button} type="button" onClick={toggle} aria-pressed={on} aria-label={on ? "Remove from saved jobs" : "Save job"} className="text-muted hover:bg-raised hover:text-soft grid size-11 shrink-0 place-items-center rounded-full">
      <Icon key={String(on)} className={clsx("size-5", on && "pop text-solar")} aria-hidden />
    </button>
  );
}

export function JobRow({ job, match, saved, extra }: { job: JobCard; match?: MatchBrief | null; saved?: boolean; extra?: React.ReactNode }) {
  return (
    <article className="panel group relative flex gap-4 overflow-hidden p-4 sm:p-5">
      <span className="from-solar via-infrared to-violet absolute inset-y-0 left-0 w-1 origin-top scale-y-0 bg-linear-to-b transition-transform duration-500 group-hover:scale-y-100 group-focus-within:scale-y-100" aria-hidden />
      <div className="hidden sm:block">
        <CompanyTile name={job.company.name} />
      </div>
      <div className="min-w-0 flex-1">
        <h3 className="text-lg leading-snug font-semibold">
          <Link href={`/jobs/${job.id}`} className="after:absolute after:inset-0 after:rounded-2xl">
            {job.title}
          </Link>
        </h3>
        <p className="text-muted mt-0.5">{job.company.name}</p>
        <p className="text-muted mt-2 flex flex-wrap gap-x-4 gap-y-1 text-sm">
          <span className="inline-flex items-center gap-1.5">
            <MapPin className="size-3.5" aria-hidden /> {placeText(job)}
            {job.arrangement !== "unspecified" && `, ${job.arrangement}`}
          </span>
          <span className="inline-flex items-center gap-1.5">
            <Briefcase className="size-3.5" aria-hidden /> {experienceText(job)}
          </span>
          {job.salary && <span>{salaryText(job.salary)}</span>}
        </p>
        {match && (match.matched.length > 0 || match.missing.length > 0) && (
          <p className="mt-2.5 text-sm">
            {match.matched.length > 0 && (
              <>
                <span className="text-solar font-medium">You have</span> {match.matched.slice(0, 3).join(", ")}
              </>
            )}
            {match.matched.length > 0 && match.missing.length > 0 && <span className="text-muted">. </span>}
            {match.missing.length > 0 && (
              <>
                <span className="font-medium text-[#ff8fa3]">To learn</span> {match.missing.slice(0, 3).join(", ")}
                {match.missing.length > 3 && ` +${match.missing.length - 3}`}
              </>
            )}
          </p>
        )}
        <div className="mt-3 flex flex-wrap items-center gap-2">
          {match && <ReadinessBadge readiness={match.readiness} />}
          {match?.eligibility === "blocked" && <Badge tone="bad">Requirement not met</Badge>}
          {match?.eligibility === "check" && <Badge>Check eligibility</Badge>}
          <FreshnessBadge job={job} />
          <span className="text-muted text-xs">via {job.source.provider}</span>
        </div>
      </div>
      <div className="relative z-10 flex flex-col items-center justify-between gap-2">
        {match && <Ring value={match.score} size={56} label="Profile compatibility" />}
        {saved !== undefined && <SaveButton jobId={job.id} saved={saved} />}
        {extra}
      </div>
    </article>
  );
}

/** Says plainly where the jobs come from and how current they are. */
export function DataBanner() {
  const { data, reload } = useData<DataStatus>("/jobs/status");
  const reading = data?.mode === "empty" && (data.waiting > 0 || !data.failing);
  useEffect(() => {
    if (!reading) return;
    // On the very first start the listings arrive while someone is already looking at this page.
    const timer = setInterval(() => void reload().then(() => refresh("/matches", "/jobs", "/companies")), 8000);
    return () => clearInterval(timer);
  }, [reading, reload]);
  if (!data) return null;
  if (data.mode === "demo")
    return (
      <p className="border-infrared/50 bg-infrared/10 mb-5 flex items-start gap-3 rounded-2xl border px-4 py-3 text-sm">
        <TriangleAlert className="text-coral mt-0.5 size-4 shrink-0" aria-hidden />
        These are demonstration listings, not real vacancies. Connect a job source to see live ones.
      </p>
    );
  if (data.mode === "empty")
    return (
      <p className="border-line bg-raised mb-5 flex items-start gap-3 rounded-2xl border px-4 py-3 text-sm">
        <RadioTower className={clsx("text-violet mt-0.5 size-4 shrink-0", reading && "animate-pulse-soft")} aria-hidden />
        {reading ? "Job sources are being read for the first time. Listings appear here by themselves within a few minutes." : "No job source could be reached yet, so there is nothing to show. Nothing has been made up to fill the gap."}
      </p>
    );
  return (
    <p className="text-muted mb-5 flex items-start gap-2.5 text-sm">
      <RadioTower className="text-solar mt-0.5 size-4 shrink-0" aria-hidden />
      <span>
        {plural(data.open_jobs, "open technical job")} read directly from {data.providers.join(", ")}. Last update {timeAgo(data.last_success_at)}.{data.message && <strong className="text-coral font-medium"> {data.message}</strong>}
      </span>
    </p>
  );
}

export const seniorityName = (value: string) => (value === "unstated" ? "Level not stated" : value === "intern" ? "Internship" : value === "principal" ? "Staff or principal" : `${capital(value)} level`);
