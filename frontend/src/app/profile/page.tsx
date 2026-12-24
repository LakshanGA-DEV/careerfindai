"use client";

import { GitBranch, Plus, Trash2 } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Badge, Button, Disclosure, ErrorState, Loading, PageHeader, Panel, ProgressBar } from "@/components/ui/basics";
import { Check, Field, Input, Select, SkillPicker, Textarea } from "@/components/ui/form";
import { Dialog, useToast } from "@/components/ui/overlay";
import { Documents } from "@/features/documents";
import { Private } from "@/features/private";
import { START_LEVEL } from "@/features/quick-start";
import { api, errorText } from "@/lib/api";
import { plural } from "@/lib/format";
import type { Catalog, Profile } from "@/lib/types";
import { refresh, useData } from "@/lib/use-data";

const changed = () => refresh("/profile", "/dashboard", "/matches", "/skill-gaps", "/auth/me", "/progress");

function useAction() {
  const toast = useToast();
  return async (task: () => Promise<unknown>, message?: string) => {
    try {
      await task();
      await changed();
      if (message) toast(message);
      return true;
    } catch (e) {
      toast(errorText(e), "bad");
      return false;
    }
  };
}

function Skills({ profile, catalog }: { profile: Profile; catalog: Catalog }) {
  const act = useAction();
  const known = profile.skills.map((s) => s.skill);
  return (
    <Panel>
      <h2 className="text-xl font-semibold">Skills</h2>
      <p className="text-muted mt-1">Your own rating counts a little less than a level shown in a check.</p>
      <div className="mt-4 max-w-xl">
        <Field label="Add a skill">
          {(ids) => (
            <SkillPicker
              id={ids.id}
              skills={catalog.skills.filter((s) => !known.includes(s.key))}
              value={[]}
              onChange={([skill]) => {
                if (skill) void act(() => api(`/profile/skills/${skill}`, { method: "PUT", body: { skill, level: START_LEVEL } }));
              }}
            />
          )}
        </Field>
      </div>
      <ul className="divide-line/60 mt-4 divide-y">
        {profile.skills.map((s) => (
          <li key={s.skill} className="flex flex-wrap items-center gap-x-4 gap-y-2 py-3">
            <div className="min-w-40 flex-1">
              <span className="font-medium">{s.name}</span>
              <span className="mt-1 flex flex-wrap gap-1.5">
                {s.assessed !== null && <Badge tone={s.assessed >= 2 ? "good" : "warn"}>Checked: {s.assessed_name}</Badge>}
                {(s.in_project || s.evidence.some((e) => e.kind !== "assessment")) && <Badge tone="violet">Backed by work</Badge>}
                {s.assessed === null && !s.in_project && s.evidence.length === 0 && <Badge>Your own rating</Badge>}
              </span>
            </div>
            <span className="w-44">
              <Select aria-label={`Level for ${s.name}`} value={s.claimed} onChange={(e) => act(() => api(`/profile/skills/${s.skill}`, { method: "PUT", body: { skill: s.skill, level: Number(e.target.value) } }))}>
                {catalog.levels.map((l) => (
                  <option key={l.value} value={l.value}>
                    {l.name}
                  </option>
                ))}
              </Select>
            </span>
            <Button look="quiet" size="sm" aria-label={`Remove ${s.name}`} onClick={() => act(() => api(`/profile/skills/${s.skill}`, { method: "DELETE" }))}>
              <Trash2 className="size-4" aria-hidden />
            </Button>
          </li>
        ))}
      </ul>
    </Panel>
  );
}

function RoleAndExperience({ profile, catalog }: { profile: Profile; catalog: Catalog }) {
  const act = useAction();
  const [roles, setRoles] = useState(profile.roles.map((r) => r.key));
  const [experience, setExperience] = useState(profile.experience);
  const [total, setTotal] = useState(String(profile.years_total));
  const [relevant, setRelevant] = useState(String(profile.years_relevant));
  const [field, setField] = useState(profile.current_field);
  const [links, setLinks] = useState({ portfolio_url: profile.portfolio_url, linkedin_url: profile.linkedin_url });
  const [busy, setBusy] = useState(false);
  const switching = Number(total) > Number(relevant);
  const save = async () => {
    setBusy(true);
    await act(
      () => api("/profile", { method: "PUT", body: { roles, experience, years_total: Number(total) || 0, years_relevant: Number(relevant) || 0, current_field: field, github_url: profile.github_url, ...links } }),
      "Profile saved. Your matches use it now.",
    );
    setBusy(false);
  };
  return (
    <Panel>
      <h2 className="text-xl font-semibold">Goal and experience</h2>
      <form
        className="mt-4 grid gap-4 sm:grid-cols-2"
        onSubmit={(e) => {
          e.preventDefault();
          void save();
        }}
      >
        <Field label="Main target role">
          {(ids) => (
            <Select {...ids} value={roles[0] ?? ""} onChange={(e) => setRoles([e.target.value, ...roles.slice(1).filter((r) => r !== e.target.value)])}>
              {!roles.length && <option value="">Choose a role</option>}
              {catalog.roles.map((r) => (
                <option key={r.key} value={r.key}>
                  {r.title}
                </option>
              ))}
            </Select>
          )}
        </Field>
        <Field label="Also interested in" hint="Optional second role">
          {(ids) => (
            <Select {...ids} value={roles[1] ?? ""} onChange={(e) => setRoles([roles[0], e.target.value].filter((r): r is string => Boolean(r)))}>
              <option value="">Nothing else</option>
              {catalog.roles
                .filter((r) => r.key !== roles[0])
                .map((r) => (
                  <option key={r.key} value={r.key}>
                    {r.title}
                  </option>
                ))}
            </Select>
          )}
        </Field>
        <Field label="Experience level">
          {(ids) => (
            <Select
              {...ids}
              value={experience}
              onChange={(e) => {
                const years = String(catalog.experience.find((x) => x.key === e.target.value)?.years ?? 0);
                setExperience(e.target.value);
                setTotal(years);
                setRelevant(years);
              }}
            >
              {catalog.experience.map((x) => (
                <option key={x.key} value={x.key}>
                  {x.name}
                </option>
              ))}
            </Select>
          )}
        </Field>
        <Field label="Current field" hint={switching ? "Helps to describe your change of direction" : "Optional"}>
          {(ids) => <Input {...ids} value={field} onChange={(e) => setField(e.target.value)} maxLength={80} placeholder="Student, teacher, support engineer" />}
        </Field>
        <Field label="Years of professional work">{(ids) => <Input {...ids} type="number" min={0} max={60} step={0.5} value={total} onChange={(e) => setTotal(e.target.value)} />}</Field>
        <Field label="Of those, relevant to your goal" hint="Unrelated years count a little, as transferable experience">
          {(ids) => <Input {...ids} type="number" min={0} max={60} step={0.5} value={relevant} onChange={(e) => setRelevant(e.target.value)} />}
        </Field>
        <Field label="Portfolio link">{(ids) => <Input {...ids} type="url" value={links.portfolio_url} onChange={(e) => setLinks({ ...links, portfolio_url: e.target.value })} placeholder="Optional" />}</Field>
        <Field label="LinkedIn link">{(ids) => <Input {...ids} type="url" value={links.linkedin_url} onChange={(e) => setLinks({ ...links, linkedin_url: e.target.value })} placeholder="Optional" />}</Field>
        <div className="sm:col-span-2">
          <Button type="submit" look="outline" busy={busy} disabled={!roles.length}>
            Save
          </Button>
        </div>
      </form>
    </Panel>
  );
}

function Projects({ profile, catalog }: { profile: Profile; catalog: Catalog }) {
  const act = useAction();
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ title: "", description: "", url: "", kind: "personal", skills: [] as string[] });
  const [busy, setBusy] = useState(false);
  const add = async () => {
    setBusy(true);
    if (await act(() => api("/profile/projects", { body: form }), "Project added.")) {
      setOpen(false);
      setForm({ title: "", description: "", url: "", kind: "personal", skills: [] });
    }
    setBusy(false);
  };
  const names = new Map(catalog.skills.map((s) => [s.key, s.name]));
  return (
    <Panel>
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold">Projects</h2>
          <p className="text-muted mt-1">Projects are proof of skills, and project interviews are built from them.</p>
        </div>
        <Button look="outline" size="sm" onClick={() => setOpen(true)}>
          <Plus className="size-4" aria-hidden /> Add
        </Button>
      </div>
      <ul className="divide-line/60 mt-3 divide-y">
        {profile.projects.map((p) => (
          <li key={p.id} className="flex items-start gap-3 py-3">
            <div className="min-w-0 flex-1">
              {p.url ? (
                <a href={p.url} target="_blank" rel="noreferrer" className="font-medium hover:underline">
                  {p.title}
                </a>
              ) : (
                <span className="font-medium">{p.title}</span>
              )}
              {p.description && <p className="text-muted line-clamp-2 text-[15px]">{p.description}</p>}
              <p className="mt-1.5 flex flex-wrap gap-1.5">
                {p.skills.map((s) => (
                  <Badge key={s}>{names.get(s) ?? s}</Badge>
                ))}
              </p>
            </div>
            <Button look="quiet" size="sm" aria-label={`Remove project ${p.title}`} onClick={() => act(() => api(`/profile/projects/${p.id}`, { method: "DELETE" }), "Project removed.")}>
              <Trash2 className="size-4" aria-hidden />
            </Button>
          </li>
        ))}
      </ul>
      <Dialog
        open={open}
        onClose={() => setOpen(false)}
        title="Add a project"
        footer={
          <Button busy={busy} disabled={!form.title.trim()} onClick={add}>
            Add project
          </Button>
        }
      >
        <div className="space-y-4">
          <Field label="Name">{(ids) => <Input {...ids} value={form.title} maxLength={120} onChange={(e) => setForm({ ...form, title: e.target.value })} />}</Field>
          <Field label="What it does and what you did">{(ids) => <Textarea {...ids} value={form.description} maxLength={2000} onChange={(e) => setForm({ ...form, description: e.target.value })} />}</Field>
          <Field label="Skills it shows">{(ids) => <SkillPicker id={ids.id} skills={catalog.skills} value={form.skills} onChange={(skills) => setForm({ ...form, skills })} />}</Field>
          <Field label="Kind">
            {(ids) => (
              <Select {...ids} value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
                <option value="personal">Personal</option>
                <option value="academic">Academic</option>
                <option value="open_source">Open source</option>
                <option value="professional">Professional</option>
              </Select>
            )}
          </Field>
          <Field label="Link (optional)">{(ids) => <Input {...ids} type="url" value={form.url} onChange={(e) => setForm({ ...form, url: e.target.value })} />}</Field>
        </div>
      </Dialog>
    </Panel>
  );
}

const KINDS: Record<string, string> = { professional: "Professional", internship: "Internship", freelance: "Freelance", academic: "Academic", open_source: "Open source" };

function Experiences({ profile }: { profile: Profile }) {
  const act = useAction();
  const [form, setForm] = useState({ kind: "internship", title: "", organisation: "", months: "3", relevant: true, production: false });
  const add = async () => {
    if (await act(() => api("/profile/experiences", { body: { ...form, months: Number(form.months) } }), "Experience added.")) setForm({ ...form, title: "", organisation: "" });
  };
  return (
    <Disclosure title="Experience details" hint={profile.experiences.length ? plural(profile.experiences.length, "entry", "entries") : "Internships, freelance, open source"}>
      <p className="text-muted mb-3">Each kind counts differently. A year of relevant work counts fully, an internship year counts half, and open source or academic work counts a little. In total this comes to {profile.counted_years} counted years.</p>
      <ul className="divide-line/60 divide-y">
        {profile.experiences.map((e) => (
          <li key={e.id} className="flex items-center gap-3 py-2.5">
            <span className="min-w-0 flex-1">
              <span className="font-medium">{e.title}</span>
              {e.organisation && `, ${e.organisation}`}
              <span className="text-muted block text-sm">
                {KINDS[e.kind]}, {plural(e.months, "month")}
                {!e.relevant && ", different field"}
                {e.production && ", production systems"}
              </span>
            </span>
            <Button look="quiet" size="sm" aria-label={`Remove ${e.title}`} onClick={() => act(() => api(`/profile/experiences/${e.id}`, { method: "DELETE" }))}>
              <Trash2 className="size-4" aria-hidden />
            </Button>
          </li>
        ))}
      </ul>
      <form
        className="mt-4 grid gap-4 sm:grid-cols-2"
        onSubmit={(e) => {
          e.preventDefault();
          void add();
        }}
      >
        <Field label="Kind">
          {(ids) => (
            <Select {...ids} value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
              {Object.entries(KINDS).map(([key, name]) => (
                <option key={key} value={key}>
                  {name}
                </option>
              ))}
            </Select>
          )}
        </Field>
        <Field label="Title">{(ids) => <Input {...ids} required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />}</Field>
        <Field label="Organisation">{(ids) => <Input {...ids} value={form.organisation} onChange={(e) => setForm({ ...form, organisation: e.target.value })} />}</Field>
        <Field label="Length in months">{(ids) => <Input {...ids} type="number" min={1} max={720} required value={form.months} onChange={(e) => setForm({ ...form, months: e.target.value })} />}</Field>
        <Check label="Relevant to my goal" checked={form.relevant} onChange={(e) => setForm({ ...form, relevant: e.target.checked })} />
        <Check label="Worked on systems used in production" checked={form.production} onChange={(e) => setForm({ ...form, production: e.target.checked })} />
        <div>
          <Button type="submit" look="outline" size="sm" disabled={!form.title.trim()}>
            Add experience
          </Button>
        </div>
      </form>
    </Disclosure>
  );
}

interface Repo {
  name: string;
  url: string;
  description: string;
  language: string;
  skills: string[];
}

function GitHub({ profile }: { profile: Profile }) {
  const [username, setUsername] = useState(profile.github_url.replace("https://github.com/", ""));
  const [consent, setConsent] = useState(profile.github_consent);
  const [repos, setRepos] = useState<Repo[] | null>(null);
  const [chosen, setChosen] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const act = useAction();
  const look = async () => {
    setBusy(true);
    setError("");
    try {
      const result = await api<{ repositories: Repo[] }>("/profile/github/preview", { body: { username, consent } });
      setRepos(result.repositories);
      setChosen([]);
    } catch (e) {
      setError(errorText(e));
    }
    setBusy(false);
  };
  return (
    <Disclosure title="Import from GitHub" hint="Optional">
      <form
        className="max-w-xl space-y-3"
        onSubmit={(e) => {
          e.preventDefault();
          void look();
        }}
      >
        <Field label="GitHub username" error={error} hint="Only public names, descriptions, topics and languages are read. Your code is not opened.">
          {(ids) => <Input {...ids} value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="off" />}
        </Field>
        <Check label="I agree to my public repository list being read" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
        <Button type="submit" look="outline" size="sm" busy={busy} disabled={!consent || !username.trim()}>
          <GitBranch className="size-4" aria-hidden /> Show my repositories
        </Button>
      </form>
      {repos && (
        <div className="mt-4">
          {repos.length === 0 && <p>No public repositories of your own were found.</p>}
          {repos.map((r) => (
            <Check
              key={r.name}
              checked={chosen.includes(r.name)}
              onChange={(e) => setChosen(e.target.checked ? [...chosen, r.name] : chosen.filter((n) => n !== r.name))}
              label={
                <>
                  {r.name} <span className="text-muted text-sm">{[r.language, r.description].filter(Boolean).join(". ")}</span>
                </>
              }
            />
          ))}
          {repos.length > 0 && (
            <Button size="sm" className="mt-3" disabled={!chosen.length} onClick={() => act(() => api("/profile/github/import", { body: { username, repositories: chosen } }), "Repositories added as projects.")}>
              Add {chosen.length || ""} as projects
            </Button>
          )}
        </div>
      )}
    </Disclosure>
  );
}

function ProfileContent() {
  const { data: profile, error, reload } = useData<Profile>("/profile");
  const { data: catalog } = useData<Catalog>("/catalog");
  if (error && !profile) return <ErrorState message={error.message} retry={reload} />;
  if (!profile || !catalog) return <Loading />;
  return (
    <>
      <PageHeader title="My technical profile" lead="Everything here feeds your matches, plan and interviews." />
      {profile.completeness.percent < 100 && (
        <Panel className="mb-5">
          <div className="flex items-center gap-4">
            <ProgressBar value={profile.completeness.percent} label="Profile completeness" className="flex-1" />
            <span className="font-semibold">{profile.completeness.percent}%</span>
          </div>
          <p className="text-muted mt-2 text-sm">
            Would make your matches sharper:{" "}
            {profile.completeness.missing.map((m, i) => (
              <span key={m.name}>
                {i > 0 && ", "}
                <Link href={m.link} className="text-solar underline decoration-solar/45 underline-offset-3 transition hover:decoration-solar">
                  {m.name.toLowerCase()}
                </Link>
              </span>
            ))}
            . All optional.
          </p>
        </Panel>
      )}
      <div className="grid items-start gap-5 xl:grid-cols-2">
        <Skills profile={profile} catalog={catalog} />
        <div className="space-y-5">
          <Projects profile={profile} catalog={catalog} />
          <Documents profile={profile} />
          <GitHub profile={profile} />
        </div>
      </div>
      <div className="mt-5 space-y-5">
        <RoleAndExperience profile={profile} catalog={catalog} />
        <Experiences profile={profile} />
      </div>
    </>
  );
}

export default function ProfilePage() {
  return (
    <Private needsProfile={false}>
      <ProfileContent />
    </Private>
  );
}
