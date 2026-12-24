"use client";

import clsx from "clsx";
import { ArrowLeft, Scale, SlidersHorizontal, Telescope } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { CountUp } from "@/components/motion/count-up";
import { Button, EmptyState, ErrorState, LinkButton, Loading, Neon, PageHeader, Panel, Ring, Skeleton, type Tone } from "@/components/ui/basics";
import { Check, Chips, Field, Input, Select, SkillPicker } from "@/components/ui/form";
import { CompanyTile, DataBanner, JobRow, READINESS } from "@/features/jobs";
import { plural } from "@/lib/format";
import type { Catalog, JobPage, MatchPage, Me, Profile, Readiness } from "@/lib/types";
import { useData } from "@/lib/use-data";

const ORDER: Readiness[] = ["reach", "target", "accessible"];
const COLUMN_TONE: Record<Readiness, Tone> = { reach: "violet", target: "coral", accessible: "solar" };
const PILL: Record<Readiness, string> = {
  reach: "border-violet bg-violet/25 shadow-[0_0_26px_-4px_var(--color-violet)]",
  target: "border-coral bg-coral/25 shadow-[0_0_26px_-4px_var(--color-coral)]",
  accessible: "border-solar bg-solar/20 shadow-[0_0_26px_-4px_var(--color-solar)]",
};

/** Everything that describes the current view lives in the address, so it can be shared and survives a reload. */
function useQuery() {
  const params = useSearchParams();
  const router = useRouter();
  const update = (changes: Record<string, string | string[] | null>) => {
    const next = new URLSearchParams(params.toString());
    if (!("page" in changes)) next.delete("page");
    for (const [key, value] of Object.entries(changes)) {
      next.delete(key);
      if (Array.isArray(value)) value.forEach((v) => next.append(key, v));
      else if (value) next.set(key, value);
    }
    router.replace(`/match${next.size ? `?${next}` : ""}`, { scroll: "page" in changes });
  };
  return { params, update };
}

const FILTER_KEYS = ["q", "role", "country", "city", "arrangement", "max_years", "skill", "category", "company"];

function Filters({ catalog, signedIn }: { catalog: Catalog; signedIn: boolean }) {
  const { params, update } = useQuery();
  const [query, setQuery] = useState(params.get("q") ?? "");
  const count = FILTER_KEYS.filter((k) => k !== "q" && params.has(k)).length + (params.get("everywhere") ? 1 : 0) + (params.get("all_roles") ? 1 : 0);
  const [open, setOpen] = useState(count > 0);
  const [settled, setSettled] = useState(true); // the skill list may only reach past the panel once it is fully open
  const country = params.get("country") ?? "";
  return (
    <div className="mb-5">
      <form
        role="search"
        className="flex flex-wrap gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          update({ q: query.trim() || null });
        }}
      >
        <Input type="search" aria-label="Search job title or company" placeholder="Search job title or company" className="min-w-52 flex-1" value={query} onChange={(e) => setQuery(e.target.value)} />
        <Button type="submit" look="outline">
          Search
        </Button>
        <Button look="quiet" aria-expanded={open} onClick={() => setOpen(!open)}>
          <SlidersHorizontal className="size-4" aria-hidden /> Filters{count > 0 && ` (${count})`}
        </Button>
      </form>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            data-still
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.42, ease: [0.16, 1, 0.3, 1] }}
            className={clsx(settled ? "overflow-visible" : "overflow-hidden")}
            onAnimationStart={() => setSettled(false)}
            onAnimationComplete={() => setSettled(true)}
          >
            <Panel className="mt-3 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              <Field label="Role">
                {(ids) => (
                  <Select {...ids} value={params.get("role") ?? ""} onChange={(e) => update({ role: e.target.value })}>
                    <option value="">{signedIn ? "My roles and similar" : "Any role"}</option>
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
                  <Select {...ids} value={country} onChange={(e) => update({ country: e.target.value, city: null })}>
                    <option value="">{signedIn ? "My country" : "Any country"}</option>
                    {catalog.countries.map((c) => (
                      <option key={c.code} value={c.code}>
                        {c.name}
                      </option>
                    ))}
                  </Select>
                )}
              </Field>
              <Field label="City">
                {(ids) => (
                  <Select {...ids} value={params.get("city") ?? ""} onChange={(e) => update({ city: e.target.value })}>
                    <option value="">Any city</option>
                    {catalog.cities
                      .filter((c) => !country || c.country === country)
                      .map((c) => (
                        <option key={c.name}>{c.name}</option>
                      ))}
                  </Select>
                )}
              </Field>
              <Field label="Experience asked for">
                {(ids) => (
                  <Select {...ids} value={params.get("max_years") ?? ""} onChange={(e) => update({ max_years: e.target.value })}>
                    <option value="">Any</option>
                    <option value="0">None, or not stated</option>
                    <option value="1">Up to 1 year</option>
                    <option value="2">Up to 2 years</option>
                    <option value="5">Up to 5 years</option>
                  </Select>
                )}
              </Field>
              <Field label="Company type" hint="Type of employer. It does not affect your score.">
                {(ids) => (
                  <Select {...ids} value={params.get("category") ?? ""} onChange={(e) => update({ category: e.target.value })}>
                    <option value="">Any type</option>
                    {catalog.company_categories.map((c) => (
                      <option key={c.key} value={c.key}>
                        {c.name}
                      </option>
                    ))}
                  </Select>
                )}
              </Field>
              <Field label="Must mention these skills">{(ids) => <SkillPicker id={ids.id} skills={catalog.skills} value={params.getAll("skill")} onChange={(skill) => update({ skill })} placeholder="Any skill" />}</Field>
              <div>
                <p className="mb-1.5 text-sm font-medium">Work style</p>
                <Chips
                  label="Work style"
                  multiple
                  options={[
                    { value: "remote", label: "Remote" },
                    { value: "hybrid", label: "Hybrid" },
                    { value: "onsite", label: "Onsite" },
                  ]}
                  value={params.getAll("arrangement")}
                  onChange={(arrangement) => update({ arrangement })}
                />
              </div>
              {signedIn && (
                <div>
                  <Check label="Show jobs in every country" checked={params.get("everywhere") === "true"} onChange={(e) => update({ everywhere: e.target.checked ? "true" : null })} />
                  <Check label="Show every kind of role" checked={params.get("all_roles") === "true"} onChange={(e) => update({ all_roles: e.target.checked ? "true" : null })} />
                </div>
              )}
              {count > 0 && (
                <div className="self-end">
                  <Button look="quiet" onClick={() => update(Object.fromEntries([...FILTER_KEYS, "everywhere", "all_roles"].map((k) => [k, null])))}>
                    Clear filters
                  </Button>
                </div>
              )}
            </Panel>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

function Column({ readiness, query, onOpen }: { readiness: Readiness; query: string; onOpen: () => void }) {
  const { data } = useData<MatchPage>(`/matches?${query}${query && "&"}readiness=${readiness}`);
  const info = READINESS[readiness];
  return (
    <Neon tone={COLUMN_TONE[readiness]} className="flex flex-col p-5 sm:p-6">
      <h2 className="flex items-baseline justify-between text-xl font-semibold">
        {info.name}
        <span className="text-3xl">{data ? <CountUp value={data.total} /> : ""}</span>
      </h2>
      <p className="text-muted mt-1 min-h-12 text-sm">{info.line}</p>
      {!data ? (
        <Skeleton className="mt-3 h-64" />
      ) : data.items.length ? (
        <>
          <ul className="mt-2 flex-1" data-stagger>
            {data.items.slice(0, 5).map(({ job, match }) => (
              <li key={job.id}>
                <Link href={`/jobs/${job.id}`} className="hover:from-infrared/20 -mx-2.5 flex items-center gap-3 rounded-xl from-transparent to-transparent px-2.5 py-2.5 transition-[padding,background] duration-300 hover:bg-linear-to-r hover:pl-4">
                  <CompanyTile name={job.company.name} size="sm" />
                  <span className="min-w-0 flex-1">
                    <span className="line-clamp-2 leading-snug font-medium">{job.title}</span>
                    <span className="text-muted line-clamp-1 text-sm">{job.company.name}</span>
                  </span>
                  <Ring value={match.score} size={42} label="Profile compatibility" />
                </Link>
              </li>
            ))}
          </ul>
          <Button look="outline" size="sm" className="mt-3 w-full" onClick={onOpen}>
            See all {data.total}
          </Button>
        </>
      ) : (
        <p className="text-muted mt-4 flex-1 text-[15px]">{readiness === "accessible" ? "None right now. Closing one or two gaps usually moves a Target here." : "None right now with these filters."}</p>
      )}
    </Neon>
  );
}

function Pager({ page, pages, onPage }: { page: number; pages: number; onPage: (page: number) => void }) {
  if (pages <= 1) return null;
  return (
    <nav aria-label="Pages" className="mt-6 flex items-center justify-center gap-3">
      <Button look="outline" size="sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>
        Previous
      </Button>
      <span className="text-muted text-sm">
        Page {page} of {pages}
      </span>
      <Button look="outline" size="sm" disabled={page >= pages} onClick={() => onPage(page + 1)}>
        Next
      </Button>
    </nav>
  );
}

function NothingFound({ signedIn }: { signedIn: boolean }) {
  const { update } = useQuery();
  return (
    <EmptyState
      icon={Telescope}
      title="No open jobs match this"
      action={
        signedIn && (
          <Button look="outline" onClick={() => update({ everywhere: "true", readiness: null })}>
            Look in every country
          </Button>
        )
      }
    >
      Try fewer filters. Only jobs that were really found at a source are listed, so an empty result means none were found.
    </EmptyState>
  );
}

function MemberMatches({ catalog }: { catalog: Catalog }) {
  const { params, update } = useQuery();
  const { data: profile } = useData<Profile>("/profile");
  const readiness = params.get("readiness") as Readiness | null;
  const base = new URLSearchParams([...params].filter(([k]) => FILTER_KEYS.includes(k) || k === "everywhere" || k === "all_roles")).toString();
  const listPath = `/matches?${new URLSearchParams([...new URLSearchParams(base), ...(readiness ? [["readiness", readiness]] : []), ["page", params.get("page") ?? "1"]] as [string, string][])}`;
  const { data, error, reload } = useData<MatchPage>(readiness || params.get("view") === "list" ? listPath : `/matches?${base}`);
  const asList = Boolean(readiness) || params.get("view") === "list";
  const experience = catalog.experience.find((x) => x.key === profile?.experience)?.name;
  return (
    <>
      <PageHeader
        title="Career Match"
        lead={
          profile ? (
            <>
              Based on your profile: <strong className="text-soft font-medium">{profile.roles.map((r) => r.title).join(", ")}</strong>, {experience?.toLowerCase()},{" "}
              {profile.skills
                .slice(0, 4)
                .map((s) => s.name)
                .join(", ")}
              {profile.skills.length > 4 && ` and ${profile.skills.length - 4} more`}.{" "}
              <Link href="/profile" className="text-solar underline decoration-solar/45 underline-offset-3 transition hover:decoration-solar">
                Edit
              </Link>
            </>
          ) : (
            "Real openings, compared with your profile."
          )
        }
        action={
          <LinkButton look="outline" href="/compare">
            <Scale className="size-4.5" aria-hidden /> Compare jobs
          </LinkButton>
        }
      />
      <DataBanner />
      <Filters catalog={catalog} signedIn />
      {error && !data && <ErrorState message={error.message} retry={reload} />}
      {!data && !error && <Loading />}
      {data && (
        <>
          <div role="group" aria-label="Readiness" className="-mx-2 mb-3 flex gap-2 overflow-x-auto px-2 pt-2 pb-4">
            {asList && (
              <Button look="quiet" size="sm" onClick={() => update({ readiness: null, view: null })}>
                <ArrowLeft className="size-4" aria-hidden /> Overview
              </Button>
            )}
            {ORDER.map((key) => (
              <button
                key={key}
                type="button"
                aria-pressed={readiness === key}
                onClick={() => update({ readiness: readiness === key ? null : key })}
                className={clsx("press border-line relative min-h-11 rounded-full border-[1.5px] px-5 text-[15px] font-semibold whitespace-nowrap transition-colors", readiness !== key && "text-muted hover:border-violet/60 hover:text-soft")}
              >
                {readiness === key && <motion.span layoutId="readiness" transition={{ type: "spring", stiffness: 380, damping: 32 }} className={clsx("absolute -inset-[1.5px] rounded-full border-[1.5px]", PILL[key])} aria-hidden />}
                <span className="relative">
                  {READINESS[key].name} <span className="font-normal opacity-80">{data.counts[key]}</span>
                </span>
              </button>
            ))}
          </div>
          {data.counts.reach + data.counts.target + data.counts.accessible === 0 ? (
            <NothingFound signedIn />
          ) : asList ? (
            <>
              {readiness && <p className="text-muted mb-4">{READINESS[readiness].line}</p>}
              <div className="space-y-3">
                {data.items.map((item) => (
                  <JobRow key={item.job.id} job={item.job} match={item.match} saved={item.saved} />
                ))}
              </div>
              <Pager page={data.page} pages={data.pages} onPage={(page) => update({ page: String(page) })} />
            </>
          ) : (
            <div className="grid gap-4 lg:grid-cols-3">
              {ORDER.map((key) => (
                <Column key={key} readiness={key} query={base} onOpen={() => update({ readiness: key })} />
              ))}
            </div>
          )}
          <p className="text-muted mt-6 max-w-3xl text-sm">
            Groups are relative to you. The same job can be Reach for one person and Accessible for another, and the type of company plays no part. A compatibility score is not a chance of being hired, so apply wherever you are interested.
          </p>
        </>
      )}
    </>
  );
}

function VisitorJobs({ catalog }: { catalog: Catalog }) {
  const { params, update } = useQuery();
  const query = new URLSearchParams([...params].filter(([k]) => FILTER_KEYS.includes(k) || k === "page")).toString();
  const { data, error, reload } = useData<JobPage>(`/jobs?${query}`);
  return (
    <>
      <PageHeader title="Open jobs" lead="Every listing links to its original source. Create a profile to see how each one fits you." action={<LinkButton href="/">See my matches</LinkButton>} />
      <DataBanner />
      <Filters catalog={catalog} signedIn={false} />
      {error && !data && <ErrorState message={error.message} retry={reload} />}
      {!data && !error && <Loading />}
      {data && (
        <>
          <p className="text-muted mb-3 text-sm">{plural(data.total, "job")}</p>
          {data.items.length ? (
            <div className="space-y-3">
              {data.items.map((job) => (
                <JobRow key={job.id} job={job} />
              ))}
            </div>
          ) : (
            <NothingFound signedIn={false} />
          )}
          <Pager page={data.page} pages={data.pages} onPage={(page) => update({ page: String(page) })} />
        </>
      )}
    </>
  );
}

function MatchContent() {
  const { data: me, error, reload } = useData<Me | null>("/auth/me");
  const { data: catalog } = useData<Catalog>("/catalog");
  if (error && me === undefined) return <ErrorState message={error.message} retry={reload} />;
  if (me === undefined || !catalog) return <Loading />;
  return me?.onboarded ? <MemberMatches catalog={catalog} /> : <VisitorJobs catalog={catalog} />;
}

export default function MatchPageView() {
  return (
    <Suspense fallback={<Loading />}>
      <MatchContent />
    </Suspense>
  );
}
