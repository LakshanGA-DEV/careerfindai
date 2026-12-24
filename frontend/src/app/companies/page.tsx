"use client";

import { Building2 } from "lucide-react";
import Link from "next/link";
import { useDeferredValue, useState } from "react";
import { Badge, EmptyState, ErrorState, Loading, PageHeader } from "@/components/ui/basics";
import { Check, Input, Select } from "@/components/ui/form";
import { CompanyTile, READINESS } from "@/features/jobs";
import { plural } from "@/lib/format";
import type { Catalog, CompanyCard } from "@/lib/types";
import { useData } from "@/lib/use-data";

export default function CompaniesPage() {
  const { data: catalog } = useData<Catalog>("/catalog");
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [role, setRole] = useState("");
  const [hiring, setHiring] = useState(false);
  const search = useDeferredValue(query);
  const { data, error, reload } = useData<CompanyCard[]>(`/companies?${new URLSearchParams({ q: search, category, role, hiring: String(hiring) })}`);
  return (
    <>
      <PageHeader title="Company Insights" lead="Research employers, even when they have no open job here. Company type and your readiness are separate things." />
      <div className="mb-6 grid items-center gap-3 md:grid-cols-[1.4fr_1fr_1fr_auto]">
        <Input type="search" aria-label="Search company or industry" placeholder="Search company or industry" value={query} onChange={(e) => setQuery(e.target.value)} />
        <Select aria-label="Company type" value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">Any company type</option>
          {catalog?.company_categories.map((c) => (
            <option key={c.key} value={c.key}>
              {c.name}
            </option>
          ))}
        </Select>
        <Select aria-label="Role" value={role} onChange={(e) => setRole(e.target.value)}>
          <option value="">Any role</option>
          {catalog?.roles.map((r) => (
            <option key={r.key} value={r.key}>
              {r.title}
            </option>
          ))}
        </Select>
        <Check label="Open jobs only" checked={hiring} onChange={(e) => setHiring(e.target.checked)} />
      </div>
      {error && !data && <ErrorState message={error.message} retry={reload} />}
      {!data && !error && <Loading />}
      {data?.length === 0 && (
        <EmptyState icon={Building2} title="No company matches that">
          Try another name or remove a filter.
        </EmptyState>
      )}
      <ul className="grid gap-4 md:grid-cols-2 2xl:grid-cols-3">
        {data?.map((c) => (
          <li key={c.slug} className="panel hover:border-violet/60 relative flex flex-col p-5 transition">
            <div className="flex items-start gap-3.5">
              <CompanyTile name={c.name} />
              <div className="min-w-0 flex-1">
                <h2 className="text-lg font-semibold">
                  <Link href={`/companies/${c.slug}`} className="after:absolute after:inset-0 after:rounded-2xl">
                    {c.name}
                  </Link>
                </h2>
                <p className="text-muted text-sm">{[c.industry, c.headquarters].filter(Boolean).join(", ") || "Details not added yet"}</p>
              </div>
            </div>
            {c.description && <p className="mt-3 line-clamp-2 text-[15px]">{c.description}</p>}
            <div className="mt-auto flex flex-wrap items-center gap-2 pt-4">
              {c.is_demo && <Badge tone="bad">Demo company</Badge>}
              {c.categories.slice(0, 2).map((x) => (
                <Badge key={x.key} tone="violet">
                  {x.name}
                </Badge>
              ))}
              <span className="text-muted ml-auto text-sm">
                {c.open_jobs ? plural(c.open_jobs, "open job") : c.has_feed ? "No technical jobs open" : "See careers page"}
                {c.fit && <span className="text-solar block text-right">Best fit: {READINESS[c.fit.readiness].name}</span>}
              </span>
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}
