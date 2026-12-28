"use client";

import { ChartNoAxesColumnIncreasing } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, type ReactNode } from "react";
import { CountUp } from "@/components/motion/count-up";
import { Badge, EmptyState, ErrorState, LinkButton, Loading, Neon, PageHeader, Panel } from "@/components/ui/basics";
import { Field, Select } from "@/components/ui/form";
import { DataBanner, seniorityName } from "@/features/jobs";
import { capital, plural, salaryText } from "@/lib/format";
import type { Catalog, Market, Me, Profile } from "@/lib/types";
import { useData } from "@/lib/use-data";

function Bars({ rows, total }: { rows: { name: ReactNode; key: string; count: number }[]; total: number }) {
  return (
    <ul className="mt-3 space-y-3">
      {rows.map((r) => (
        <li key={r.key}>
          <div className="mb-1 flex justify-between gap-3 text-[15px]">
            <span>{r.name}</span>
            <span className="text-muted tabular-nums">{r.count}</span>
          </div>
          <span className="bg-line/70 block h-2 overflow-hidden rounded-full" aria-hidden>
            <span className="from-violet to-infrared block h-full rounded-full bg-linear-to-r" style={{ width: `${total ? (100 * r.count) / total : 0}%` }} />
          </span>
        </li>
      ))}
    </ul>
  );
}

const ARRANGEMENT: Record<string, string> = { remote: "Remote", hybrid: "Hybrid", onsite: "Onsite", unspecified: "Not stated" };

function Report({ data, country }: { data: Market; country: string }) {
  if (!data.total)
    return (
      <EmptyState icon={ChartNoAxesColumnIncreasing} title="No open jobs to count here" action={<LinkButton href={`/market?role=${data.role}&country=all`}>Look in every country</LinkButton>}>
        Only listings that were really read are counted, so nothing is estimated for this choice.
      </EmptyState>
    );
  const jobs = `/match?role=${data.role}${country ? `&country=${country}` : "&everywhere=true"}`;
  return (
    <>
      <div className="mb-5 grid gap-4 sm:grid-cols-3">
        {(
          [
            ["solar", data.total, "open jobs"],
            ["coral", data.companies, data.companies === 1 ? "employer" : "employers"],
            ["violet", data.experience.slice(0, 2).reduce((sum, b) => sum + b.count, 0), "ask for a year or less, or do not say"],
          ] as const
        ).map(([tone, value, label]) => (
          <Neon key={label} tone={tone} className="p-5">
            <p className="font-display text-4xl font-semibold">
              <CountUp value={value} />
            </p>
            <p className="text-muted mt-1">{label}</p>
          </Neon>
        ))}
      </div>
      {data.total < 10 && <p className="border-molten/45 bg-molten/8 mb-5 rounded-2xl border px-4 py-3">Few listings, so read this as examples and not as a trend.</p>}
      <div className="grid gap-5 xl:grid-cols-[1.4fr_1fr]">
        <Panel>
          <h2 className="text-xl font-semibold">Skills these jobs name</h2>
          <p className="text-muted text-sm">Share of the {plural(data.readable, "listing")} that name any skill. The bright part is required, the rest is preferred.</p>
          <ul className="mt-4 space-y-3.5">
            {data.skills.map((s) => (
              <li key={s.skill}>
                <div className="mb-1.5 flex items-baseline justify-between gap-3">
                  <span className="flex flex-wrap items-center gap-2">
                    <Link href={data.personal ? `/learn/${s.skill}` : `/match?role=${data.role}&skill=${s.skill}`} className="font-medium hover:underline">
                      {s.name}
                    </Link>
                    {s.level > 0 && <Badge tone="good">You have it</Badge>}
                  </span>
                  <span className="text-muted shrink-0 text-sm tabular-nums">
                    {s.share}%, {plural(s.count, "job")}
                  </span>
                </div>
                <span className="bg-line/70 flex h-2.5 overflow-hidden rounded-full" aria-hidden>
                  <span className="from-solar to-infrared h-full bg-linear-to-r" style={{ width: `${(100 * s.required) / data.readable}%` }} />
                  <span className="bg-violet/60 h-full" style={{ width: `${(100 * (s.count - s.required)) / data.readable}%` }} />
                </span>
              </li>
            ))}
          </ul>
        </Panel>
        <div className="space-y-5">
          <Panel>
            <h2 className="text-xl font-semibold">Experience asked for</h2>
            <Bars total={data.total} rows={data.experience.map((b) => ({ key: b.name, name: b.name, count: b.count }))} />
          </Panel>
          <Panel>
            <h2 className="text-xl font-semibold">Level and work style</h2>
            <p className="mt-3 flex flex-wrap gap-2">
              {data.levels.map((l) => (
                <Badge key={l.name}>
                  {seniorityName(l.name)}: {l.count}
                </Badge>
              ))}
            </p>
            <p className="mt-2 flex flex-wrap gap-2">
              {data.arrangements.map((a) => (
                <Badge key={a.name} tone="violet">
                  {ARRANGEMENT[a.name] ?? capital(a.name)}: {a.count}
                </Badge>
              ))}
            </p>
          </Panel>
          <Panel>
            <h2 className="text-xl font-semibold">Employers</h2>
            <Bars
              total={data.total}
              rows={data.employers.map((e) => ({
                key: e.slug,
                count: e.count,
                name: (
                  <Link href={`/companies/${e.slug}`} className="hover:underline">
                    {e.name}
                  </Link>
                ),
              }))}
            />
          </Panel>
          {data.cities.length > 0 && (
            <Panel>
              <h2 className="text-xl font-semibold">Cities</h2>
              <Bars total={data.total} rows={data.cities.map((c) => ({ key: c.name, name: c.name, count: c.count }))} />
            </Panel>
          )}
          <Panel>
            <h2 className="text-xl font-semibold">Pay</h2>
            {data.pay.length ? (
              data.pay.map((p) => (
                <p key={p.currency} className="mt-2">
                  <strong className="font-medium">{salaryText({ low: p.low, high: p.high, currency: p.currency, period: "year", kind: "stated" })}</strong>
                  <span className="text-muted block text-sm">Middle of {p.count} listings that state it</span>
                </p>
              ))
            ) : (
              <p className="text-muted mt-2">{data.pay_stated ? `Only ${plural(data.pay_stated, "listing states", "listings state")} pay, which is too few to compare.` : "None of these listings states its pay."}</p>
            )}
          </Panel>
        </div>
      </div>
      <div className="mt-6 flex flex-wrap items-center gap-4">
        <LinkButton href={jobs}>See these jobs</LinkButton>
        <p className="text-muted max-w-2xl flex-1 text-sm">Counted from the job boards that CareerForge reads. That is a part of the market, not all of it.</p>
      </div>
    </>
  );
}

function MarketContent() {
  const params = useSearchParams();
  const router = useRouter();
  const { data: me } = useData<Me | null>("/auth/me");
  const { data: profile } = useData<Profile>(me?.onboarded ? "/profile" : null);
  const { data: catalog, error: catalogError, reload: reloadCatalog } = useData<Catalog>("/catalog");
  const ready = me !== undefined && (!me?.onboarded || profile !== undefined);
  const role = params.get("role") ?? profile?.roles[0]?.key ?? "software-engineer";
  const chosen = params.get("country") ?? profile?.preferences.country ?? "";
  const country = chosen === "all" ? "" : chosen;
  const { data, error, reload } = useData<Market>(ready ? `/market?role=${role}&country=${country}` : null);
  if (catalogError && !catalog) return <ErrorState message={catalogError.message} retry={reloadCatalog} />;
  if (!catalog || !ready) return <Loading />;
  const go = (next: { role?: string; country?: string }) => router.replace(`/market?role=${next.role ?? role}&country=${(next.country ?? chosen) || "all"}`, { scroll: false });
  return (
    <>
      <PageHeader title="Job Market" lead="What open jobs ask for right now, counted from the listings themselves." />
      <DataBanner />
      <Panel className="mb-5 grid gap-4 sm:grid-cols-2">
        <Field label="Role">
          {(ids) => (
            <Select {...ids} value={role} onChange={(e) => go({ role: e.target.value })}>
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
            <Select {...ids} value={country || "all"} onChange={(e) => go({ country: e.target.value })}>
              <option value="all">Every country</option>
              {catalog.countries.map((c) => (
                <option key={c.code} value={c.code}>
                  {c.name}
                </option>
              ))}
            </Select>
          )}
        </Field>
      </Panel>
      {error && !data ? <ErrorState message={error.message} retry={reload} /> : data ? <Report data={data} country={country} /> : <Loading />}
    </>
  );
}

export default function MarketPage() {
  return (
    <Suspense fallback={<Loading />}>
      <MarketContent />
    </Suspense>
  );
}
