"use client";

import clsx from "clsx";
import { BellRing, Bookmark, Building2, ClipboardList, Trash2 } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Badge, Button, EmptyState, ErrorState, LinkButton, Loading, PageHeader, Panel } from "@/components/ui/basics";
import { Check, Chips, Field, Select, SkillPicker, Textarea } from "@/components/ui/form";
import { Confirm, Dialog, useToast } from "@/components/ui/overlay";
import { CompanyTile, FreshnessBadge, JobRow } from "@/features/jobs";
import { Private } from "@/features/private";
import { api, errorText } from "@/lib/api";
import { capital, plural, shortDate, timeAgo } from "@/lib/format";
import type { Catalog, CompanyCard, JobCard, MatchBrief } from "@/lib/types";
import { refresh, useData } from "@/lib/use-data";

const TABS = [
  { key: "jobs", label: "Saved jobs" },
  { key: "companies", label: "Companies" },
  { key: "applications", label: "Applications" },
  { key: "alerts", label: "Job alerts" },
];

function SavedJobs() {
  const { data, error, reload } = useData<{ job: JobCard; is_target: boolean; match: MatchBrief | null }[]>("/saved");
  const toast = useToast();
  if (error && !data) return <ErrorState message={error.message} retry={reload} />;
  if (!data) return <Loading />;
  if (!data.length)
    return (
      <EmptyState icon={Bookmark} title="No saved jobs yet" action={<LinkButton href="/match">Find jobs</LinkButton>}>
        Jobs you save shape your skill gaps and learning plan.
      </EmptyState>
    );
  const setTarget = async (id: string, isTarget: boolean) => {
    try {
      await api(`/saved/${id}`, { method: "PUT", body: { is_target: isTarget } });
      await refresh("/saved", "/skill-gaps", "/dashboard");
    } catch (e) {
      toast(errorText(e), "bad");
    }
  };
  return (
    <>
      {data.length > 1 && (
        <div className="mb-4">
          <LinkButton look="outline" size="sm" href={`/compare?jobs=${data.slice(0, 3).map((d) => d.job.id).join(",")}`}>
            Compare {data.length > 3 ? "the latest 3" : "these"}
          </LinkButton>
        </div>
      )}
      <ul className="space-y-4">
        {data.map((row) => (
          <li key={row.job.id}>
            <JobRow job={row.job} match={row.match} saved />
            <Check className="ml-2 text-[15px]" label="Use this job for my learning plan" checked={row.is_target} onChange={(e) => setTarget(row.job.id, e.target.checked)} />
          </li>
        ))}
      </ul>
    </>
  );
}

function SavedCompanies() {
  const { data, error, reload } = useData<CompanyCard[]>("/companies?saved=true");
  if (error && !data) return <ErrorState message={error.message} retry={reload} />;
  if (!data) return <Loading />;
  if (!data.length)
    return (
      <EmptyState icon={Building2} title="No saved companies yet" action={<LinkButton href="/companies">Explore companies</LinkButton>}>
        Save employers you want to follow, even when they have no open job.
      </EmptyState>
    );
  return (
    <ul className="grid gap-3 md:grid-cols-2">
      {data.map((c) => (
        <li key={c.slug}>
          <Link href={`/companies/${c.slug}`} className="panel hover:border-violet/60 flex items-center gap-4 p-4">
            <CompanyTile name={c.name} />
            <span>
              <span className="block font-medium">{c.name}</span>
              <span className="text-muted text-sm">{c.open_jobs ? plural(c.open_jobs, "open job") : "No open jobs here"}</span>
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

const STATUSES = ["interested", "saved", "applied", "interviewing", "offer", "rejected", "withdrawn"];
interface ApplicationRow {
  id: string;
  job: JobCard;
  status: string;
  notes: string;
  history: { status: string; at: string }[];
}

function ApplicationItem({ row }: { row: ApplicationRow }) {
  const [notes, setNotes] = useState(row.notes);
  const [removing, setRemoving] = useState(false);
  const toast = useToast();
  const update = async (body: { status?: string; notes?: string }) => {
    try {
      await api(`/applications/${row.id}`, { method: "PATCH", body });
      await refresh("/applications", "/dashboard", "/progress");
      toast("Application updated.");
    } catch (e) {
      toast(errorText(e), "bad");
    }
  };
  const remove = async () => {
    try {
      await api(`/applications/${row.id}`, { method: "DELETE" });
      await refresh("/applications", "/dashboard");
    } catch (e) {
      toast(errorText(e), "bad");
      setRemoving(false);
    }
  };
  return (
    <li className="panel p-5">
      <div className="flex flex-wrap items-start gap-4">
        <div className="min-w-56 flex-1">
          <h2 className="text-lg font-semibold">
            <Link href={`/jobs/${row.job.id}`} className="hover:underline">
              {row.job.title}
            </Link>
          </h2>
          <p className="text-muted">{row.job.company.name}</p>
          <div className="mt-2">
            <FreshnessBadge job={row.job} />
          </div>
        </div>
        <Field label="Status" className="w-48">
          {(ids) => (
            <Select {...ids} value={row.status} onChange={(e) => update({ status: e.target.value })}>
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {capital(s)}
                </option>
              ))}
            </Select>
          )}
        </Field>
      </div>
      <details className="mt-3">
        <summary className="text-solar min-h-10 py-2 text-[15px] font-medium">Notes and history</summary>
        <Field label="Notes">{(ids) => <Textarea {...ids} value={notes} onChange={(e) => setNotes(e.target.value)} />}</Field>
        <div className="mt-2 flex flex-wrap gap-2">
          <Button look="outline" size="sm" disabled={notes === row.notes} onClick={() => update({ notes })}>
            Save notes
          </Button>
          <Button look="quiet" size="sm" onClick={() => setRemoving(true)}>
            <Trash2 className="size-4" aria-hidden /> Remove
          </Button>
        </div>
        <ol className="text-muted mt-4 space-y-1 text-sm">
          {row.history.map((h) => (
            <li key={h.at}>
              {capital(h.status)}, {shortDate(h.at)}
            </li>
          ))}
        </ol>
      </details>
      <Confirm open={removing} onClose={() => setRemoving(false)} onConfirm={remove} title="Remove this application?" action="Remove">
        Its notes and history are deleted. The job itself stays available.
      </Confirm>
    </li>
  );
}

function Applications() {
  const { data, error, reload } = useData<ApplicationRow[]>("/applications");
  if (error && !data) return <ErrorState message={error.message} retry={reload} />;
  if (!data) return <Loading />;
  if (!data.length)
    return (
      <EmptyState icon={ClipboardList} title="No applications yet" action={<LinkButton href="/match">Find a job to apply for</LinkButton>}>
        Open a job and choose &ldquo;I applied&rdquo; to follow it here.
      </EmptyState>
    );
  return (
    <>
      <p className="text-muted mb-4">You update these yourself. Employers do not send their status here.</p>
      <ul className="space-y-3">
        {data.map((row) => (
          <ApplicationItem key={row.id} row={row} />
        ))}
      </ul>
    </>
  );
}

interface Alert {
  id: string;
  name: string;
  filters: { roles?: string[]; skills?: string[]; country?: string; arrangements?: string[]; companies?: string[]; max_years?: number | null };
  min_score: number;
  enabled: boolean;
  checked_at: string;
}

function AlertDialog({ open, onClose, catalog }: { open: boolean; onClose: () => void; catalog: Catalog }) {
  const [role, setRole] = useState("");
  const [country, setCountry] = useState("");
  const [skills, setSkills] = useState<string[]>([]);
  const [arrangements, setArrangements] = useState<string[]>([]);
  const [score, setScore] = useState(50);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const roleName = catalog.roles.find((r) => r.key === role)?.title ?? "Any role";
  const place = catalog.countries.find((c) => c.code === country)?.name;
  const create = async () => {
    setBusy(true);
    setError("");
    try {
      await api("/alerts", { body: { name: place ? `${roleName} in ${place}` : roleName, min_score: score, filters: { roles: role ? [role] : [], country, skills, arrangements } } });
      await refresh("/alerts");
      onClose();
    } catch (e) {
      setError(errorText(e));
    }
    setBusy(false);
  };
  return (
    <Dialog open={open} onClose={onClose} title="New job alert" footer={<Button busy={busy} onClick={create}>Create alert</Button>}>
      <div className="space-y-4">
        <Field label="Role">
          {(ids) => (
            <Select {...ids} value={role} onChange={(e) => setRole(e.target.value)}>
              <option value="">Any role</option>
              {catalog.roles.map((r) => (
                <option key={r.key} value={r.key}>
                  {r.title}
                </option>
              ))}
            </Select>
          )}
        </Field>
        <Field label="Country">
          {(ids) => (
            <Select {...ids} value={country} onChange={(e) => setCountry(e.target.value)}>
              <option value="">Any country</option>
              {catalog.countries.map((c) => (
                <option key={c.code} value={c.code}>
                  {c.name}
                </option>
              ))}
            </Select>
          )}
        </Field>
        <Field label="Must mention these skills">{(ids) => <SkillPicker id={ids.id} skills={catalog.skills} value={skills} onChange={setSkills} placeholder="Any skill" />}</Field>
        <div>
          <p className="mb-1.5 text-sm font-medium">Work style</p>
          <Chips label="Work style" multiple value={arrangements} onChange={setArrangements} options={["remote", "hybrid", "onsite"].map((v) => ({ value: v, label: capital(v) }))} />
        </div>
        <Field label={`Compatibility of at least ${score}`}>{(ids) => <input {...ids} type="range" min={0} max={90} step={10} value={score} onChange={(e) => setScore(Number(e.target.value))} className="accent-solar h-11 w-full" />}</Field>
        {error && (
          <p role="alert" className="text-[#ff8fa3]">
            {error}
          </p>
        )}
      </div>
    </Dialog>
  );
}

function Alerts() {
  const { data, error, reload } = useData<Alert[]>("/alerts");
  const { data: catalog } = useData<Catalog>("/catalog");
  const [open, setOpen] = useState(false);
  const toast = useToast();
  if (error && !data) return <ErrorState message={error.message} retry={reload} />;
  if (!data || !catalog) return <Loading />;
  const change = async (task: Promise<unknown>) => {
    try {
      await task;
      await refresh("/alerts");
    } catch (e) {
      toast(errorText(e), "bad");
    }
  };
  const describe = (a: Alert) =>
    [
      a.filters.roles?.map((r) => catalog.roles.find((x) => x.key === r)?.title).join(", ") || "Any role",
      a.filters.country && catalog.countries.find((c) => c.code === a.filters.country)?.name,
      a.filters.skills?.map((s) => catalog.skills.find((x) => x.key === s)?.name).join(", "),
      a.filters.arrangements?.join(" or "),
      `compatibility ${a.min_score} or higher`,
    ]
      .filter(Boolean)
      .join(", ");
  return (
    <>
      {data.length ? (
        <>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <p className="text-muted">Alerts appear under the bell. Each job is announced once.</p>
            <Button look="outline" onClick={() => setOpen(true)}>
              New alert
            </Button>
          </div>
          <ul className="space-y-3">
            {data.map((a) => (
              <li key={a.id}>
                <Panel className="flex flex-wrap items-center gap-4">
                  <div className="min-w-56 flex-1">
                    <h2 className="text-lg font-semibold">{a.name}</h2>
                    <p className="text-muted">{describe(a)}</p>
                    <p className="text-muted mt-1 text-sm">Checked {timeAgo(a.checked_at)}</p>
                  </div>
                  <Badge tone={a.enabled ? "good" : "neutral"}>{a.enabled ? "On" : "Paused"}</Badge>
                  <Button look="quiet" size="sm" onClick={() => change(api(`/alerts/${a.id}`, { method: "PUT", body: { name: a.name, filters: a.filters, min_score: a.min_score, enabled: !a.enabled } }))}>
                    {a.enabled ? "Pause" : "Turn on"}
                  </Button>
                  <Button look="quiet" size="sm" aria-label={`Delete alert ${a.name}`} onClick={() => change(api(`/alerts/${a.id}`, { method: "DELETE" }))}>
                    <Trash2 className="size-4" aria-hidden />
                  </Button>
                </Panel>
              </li>
            ))}
          </ul>
        </>
      ) : (
        <EmptyState icon={BellRing} title="Hear about new matches" action={<Button onClick={() => setOpen(true)}>Create an alert</Button>}>
          You are told inside the app when a newly found job fits your filters.
        </EmptyState>
      )}
      <AlertDialog open={open} onClose={() => setOpen(false)} catalog={catalog} />
    </>
  );
}

function BookmarksContent() {
  const tab = useSearchParams().get("tab") ?? "jobs";
  return (
    <>
      <PageHeader title="Bookmarks" />
      <nav aria-label="Bookmarks" className="border-line mb-6 flex gap-1 overflow-x-auto border-b">
        {TABS.map((t) => (
          <Link key={t.key} href={`/bookmarks?tab=${t.key}`} aria-current={tab === t.key ? "page" : undefined} className={clsx("-mb-px min-h-11 border-b-2 px-4 py-2.5 font-medium whitespace-nowrap", tab === t.key ? "border-solar" : "text-muted hover:text-soft border-transparent")}>
            {t.label}
          </Link>
        ))}
      </nav>
      {tab === "companies" ? <SavedCompanies /> : tab === "applications" ? <Applications /> : tab === "alerts" ? <Alerts /> : <SavedJobs />}
    </>
  );
}

export default function BookmarksPage() {
  return (
    <Private>
      <Suspense fallback={<Loading />}>
        <BookmarksContent />
      </Suspense>
    </Private>
  );
}
