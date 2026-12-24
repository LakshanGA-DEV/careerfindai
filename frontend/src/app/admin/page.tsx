"use client";

import { useState, type ReactNode } from "react";
import { Badge, Button, Disclosure, EmptyState, ErrorState, LinkButton, Loading, PageHeader, Panel } from "@/components/ui/basics";
import { Chips, Field, Input, Select } from "@/components/ui/form";
import { useToast } from "@/components/ui/overlay";
import { Private } from "@/features/private";
import { api, errorText } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import type { CompanyCard, Me } from "@/lib/types";
import { refresh, useData } from "@/lib/use-data";

type Row = Record<string, string | number | boolean | null>;

function Table({ rows, columns, action }: { rows: Row[]; columns: [string, (row: Row) => ReactNode][]; action?: (row: Row) => ReactNode }) {
  if (!rows.length) return <p className="text-muted">Nothing to show.</p>;
  return (
    <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Table, scrolls sideways">
      <table className="w-full min-w-[44rem] text-left text-sm">
        <thead>
          <tr className="border-line text-muted border-b">
            {columns.map(([name]) => (
              <th key={name} scope="col" className="px-2 py-2 font-medium">
                {name}
              </th>
            ))}
            {action && (
              <th scope="col" className="px-2 py-2">
                <span className="sr-only">Actions</span>
              </th>
            )}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={String(row.id ?? i)} className="border-line/50 border-b align-top">
              {columns.map(([name, render]) => (
                <td key={name} className="max-w-xs px-2 py-2.5 break-words">
                  {render(row)}
                </td>
              ))}
              {action && <td className="px-2 py-1.5 text-right whitespace-nowrap">{action(row)}</td>}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

interface Overview {
  users: number;
  active_week: number;
  jobs: Record<string, number>;
  events_week: Record<string, number>;
  model: { enabled: boolean; name: string; calls_today: number; cost_today: number; tokens_today: number; daily_budget: number };
  errors_today: number;
  worker_seen_at: string | null;
}

const ago = (key: string) => (row: Row) => timeAgo(row[key] as string | null);
const text = (key: string) => (row: Row) => String(row[key] ?? "");

function List({ path, columns, action }: { path: string; columns: [string, (row: Row) => ReactNode][]; action?: (row: Row) => ReactNode }) {
  const { data, error, reload } = useData<Row[]>(path);
  if (error && !data) return <ErrorState message={error.message} retry={reload} />;
  return data ? <Table rows={data} columns={columns} action={action} /> : <Loading rows={1} />;
}

function AddSource() {
  const { data: companies } = useData<CompanyCard[]>("/companies?");
  const [form, setForm] = useState({ provider: "greenhouse", board: "", company: "" });
  const [error, setError] = useState("");
  const add = async () => {
    setError("");
    try {
      await api("/admin/sources", { body: form });
      setForm({ ...form, board: "" });
      await refresh("/admin/sources");
    } catch (e) {
      setError(errorText(e));
    }
  };
  return (
    <form
      className="mt-5 grid items-end gap-3 md:grid-cols-[1fr_1fr_1fr_auto]"
      onSubmit={(e) => {
        e.preventDefault();
        void add();
      }}
    >
      <Field label="Provider">
        {(ids) => (
          <Select {...ids} value={form.provider} onChange={(e) => setForm({ ...form, provider: e.target.value })}>
            {["greenhouse", "lever", "ashby", "smartrecruiters", "adzuna", "remotive"].map((p) => (
              <option key={p}>{p}</option>
            ))}
          </Select>
        )}
      </Field>
      <Field label="Board name">{(ids) => <Input {...ids} value={form.board} onChange={(e) => setForm({ ...form, board: e.target.value })} />}</Field>
      <Field label="Company">
        {(ids) => (
          <Select {...ids} value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })}>
            <option value="">From the feed</option>
            {companies?.map((c) => (
              <option key={c.slug} value={c.slug}>
                {c.name}
              </option>
            ))}
          </Select>
        )}
      </Field>
      <Button type="submit" look="outline" disabled={!form.board.trim()}>
        Add source
      </Button>
      {error && (
        <p role="alert" className="text-[#ff8fa3] md:col-span-4">
          {error}
        </p>
      )}
    </form>
  );
}

function AdminContent() {
  const { data: me } = useData<Me | null>("/auth/me");
  const { data, error, reload } = useData<Overview>(me?.role === "admin" ? "/admin/overview" : null);
  const [kind, setKind] = useState("duplicates");
  const toast = useToast();
  if (me && me.role !== "admin") return <EmptyState title="Page not found" action={<LinkButton href="/">Go home</LinkButton>} />;
  if (error && !data) return <ErrorState message={error.message} retry={reload} />;
  if (!data) return <Loading />;
  const run = async (task: Promise<unknown>, path: string, message: string) => {
    try {
      await task;
      await refresh(path);
      toast(message);
    } catch (e) {
      toast(errorText(e), "bad");
    }
  };
  const facts: [string, ReactNode][] = [
    ["Open jobs", data.jobs.open],
    ["Expired", data.jobs.expired],
    ["Hidden duplicates", data.jobs.duplicates],
    ["Accounts", `${data.users} (${data.active_week} active this week)`],
    ["Errors today", data.errors_today],
    ["Worker last seen", timeAgo(data.worker_seen_at)],
    ["Language model", data.model.enabled ? `${data.model.name}, ${data.model.calls_today} calls and $${data.model.cost_today} of $${data.model.daily_budget} today` : "Not configured, built-in rules are used"],
  ];
  return (
    <>
      <PageHeader title="Administration" lead="Job sources, data quality and system health." />
      <Panel className="mb-5">
        <dl className="grid gap-x-8 gap-y-3 sm:grid-cols-2 xl:grid-cols-3">
          {facts.map(([name, value]) => (
            <div key={name} className="flex justify-between gap-4 sm:block">
              <dt className="text-muted text-sm">{name}</dt>
              <dd className="font-medium">{value}</dd>
            </div>
          ))}
        </dl>
      </Panel>
      <div className="space-y-3">
        <Disclosure title="Job sources" open>
          <List
            path="/admin/sources"
            columns={[
              [
                "Source",
                (r) => (
                  <>
                    {r.provider}
                    <span className="text-muted block">{r.board}</span>
                  </>
                ),
              ],
              ["Company", (r) => r.company ?? "From the feed"],
              ["State", (r) => (!r.configured ? <Badge>Needs keys</Badge> : !r.enabled ? <Badge>Off</Badge> : r.failures ? <Badge tone="bad">Failing ({r.failures})</Badge> : r.last_success_at ? <Badge tone="good">Working</Badge> : <Badge>Waiting</Badge>)],
              ["Last success", ago("last_success_at")],
              ["Last error", text("last_error")],
            ]}
            action={(r) => (
              <>
                <Button look="quiet" size="sm" disabled={!r.configured} onClick={() => run(api(`/admin/sources/${r.id}/sync`, { method: "POST" }), "/admin/runs", "Synchronisation started.")}>
                  Sync now
                </Button>
                <Button look="quiet" size="sm" onClick={() => run(api(`/admin/sources/${r.id}`, { method: "PATCH", body: { enabled: !r.enabled } }), "/admin/sources", r.enabled ? "Source turned off." : "Source turned on.")}>
                  {r.enabled ? "Turn off" : "Turn on"}
                </Button>
              </>
            )}
          />
          <AddSource />
        </Disclosure>
        <Disclosure title="Synchronisation runs">
          <List
            path="/admin/runs"
            columns={[
              ["Source", text("source")],
              ["Started", ago("started_at")],
              ["Result", (r) => <Badge tone={r.status === "succeeded" ? "good" : r.status === "failed" ? "bad" : "neutral"}>{r.status}</Badge>],
              ["Read", text("fetched")],
              ["New", text("created")],
              ["Changed", text("updated")],
              ["Closed", text("expired")],
              ["Duplicates", text("duplicates")],
              ["Not technical", text("out_of_scope")],
              ["Message", text("error")],
            ]}
          />
        </Disclosure>
        <Disclosure title="Duplicate and expired listings">
          <div className="mb-4">
            <Chips
              label="Kind"
              value={[kind]}
              onChange={([v]) => setKind(v ?? "duplicates")}
              options={[
                { value: "duplicates", label: "Duplicates" },
                { value: "expired", label: "Expired" },
              ]}
            />
          </div>
          <List
            path={`/admin/listings?kind=${kind}`}
            columns={[
              ["Title", text("title")],
              ["Company", text("company")],
              ["Source", text("source")],
              ["Last checked", ago("verified_at")],
            ]}
          />
        </Disclosure>
        <Disclosure title="Learning resources">
          <List
            path="/admin/resources"
            columns={[
              ["Topic", text("skill")],
              [
                "Resource",
                (r) => (
                  <a href={String(r.url)} target="_blank" rel="noreferrer" className="text-solar underline decoration-solar/45 underline-offset-3 transition hover:decoration-solar">
                    {r.title}
                  </a>
                ),
              ],
              ["Link check", (r) => (r.status ? `${r.status}, ${timeAgo(r.checked_at as string)}` : "Not checked")],
              ["Shown", (r) => (r.active ? "Yes" : "No")],
            ]}
            action={(r) => (
              <Button look="quiet" size="sm" onClick={() => run(api(`/admin/resources/${r.id}?active=${!r.active}`, { method: "PATCH" }), "/admin/resources", "Resource updated.")}>
                {r.active ? "Hide" : "Show"}
              </Button>
            )}
          />
        </Disclosure>
        <Disclosure title="Language model calls">
          <List
            path="/admin/model-calls"
            columns={[
              ["When", ago("created_at")],
              ["Task", text("task")],
              [
                "Model",
                (r) => (
                  <>
                    {r.model}
                    {r.is_fallback && " (fallback)"}
                  </>
                ),
              ],
              ["Result", (r) => <Badge tone={r.status === "ok" ? "good" : "bad"}>{r.status}</Badge>],
              ["Try", text("attempt")],
              ["Tokens", (r) => `${r.input_tokens} in, ${r.output_tokens} out`],
              ["Cost", (r) => `$${Number(r.estimated_cost_usd).toFixed(4)}`],
              ["Time", (r) => `${r.latency_ms} ms`],
              ["Problem", text("error")],
            ]}
          />
        </Disclosure>
        <Disclosure title="System errors">
          <List
            path="/admin/errors"
            columns={[
              ["When", ago("at")],
              ["Where", text("location")],
              ["Kind", text("kind")],
              ["Detail", text("detail")],
              ["Request", text("request_id")],
            ]}
          />
        </Disclosure>
        <Disclosure title="Product use this week" hint="Counts only">
          <ul className="grid gap-x-8 gap-y-1.5 sm:grid-cols-2">
            {Object.entries(data.events_week).map(([name, count]) => (
              <li key={name} className="flex justify-between">
                {name.replaceAll("_", " ")} <strong>{count}</strong>
              </li>
            ))}
          </ul>
          <p className="text-muted mt-3 text-sm">Use of the product is not evidence that people are being hired.</p>
        </Disclosure>
      </div>
    </>
  );
}

export default function AdminPage() {
  return (
    <Private needsProfile={false}>
      <AdminContent />
    </Private>
  );
}
