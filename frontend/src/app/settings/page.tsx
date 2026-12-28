"use client";

import { X } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button, buttonClass, ErrorState, Loading, PageHeader, Panel } from "@/components/ui/basics";
import { Chips, Field, Input, Select } from "@/components/ui/form";
import { Dialog, useToast } from "@/components/ui/overlay";
import { Private } from "@/features/private";
import { api, errorText } from "@/lib/api";
import { minutesText } from "@/lib/format";
import type { Catalog, Profile } from "@/lib/types";
import { refresh, resetData, useData } from "@/lib/use-data";

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((label, value) => ({ value, label }));

/** What was chosen from a long list, each with a way to take it back. */
function Picked({ label, items, onRemove }: { label: string; items: { key: string; name: string }[]; onRemove: (key: string) => void }) {
  if (!items.length) return null;
  return (
    <ul aria-label={label} className="flex flex-wrap gap-2 md:col-span-2">
      {items.map((item) => (
        <li key={item.key}>
          <button type="button" aria-label={`Remove ${item.name}`} onClick={() => onRemove(item.key)} className="press border-violet/50 bg-violet/15 hover:border-violet flex min-h-10 items-center gap-1.5 rounded-full border px-3.5 text-sm font-medium">
            {item.name} <X className="size-3.5" aria-hidden />
          </button>
        </li>
      ))}
    </ul>
  );
}

function Preferences({ profile, catalog }: { profile: Profile; catalog: Catalog }) {
  const [form, setForm] = useState(profile.preferences);
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const set = (change: Partial<typeof form>) => setForm({ ...form, ...change });
  const save = async () => {
    setBusy(true);
    try {
      await api("/profile/preferences", { method: "PUT", body: { ...form, salary_currency: undefined, target_date: form.target_date || null } });
      if (
        profile.preferences.minutes_per_day !== form.minutes_per_day ||
        String(profile.preferences.study_days) !== String(form.study_days) ||
        profile.preferences.revision_day !== form.revision_day ||
        String(profile.preferences.blocked_dates) !== String(form.blocked_dates)
      )
        await api("/planner/rebuild", { method: "POST" }).catch(() => undefined); // there may be no plan yet
      await refresh("/profile", "/matches", "/dashboard", "/planner", "/skill-gaps");
      toast("Settings saved.");
    } catch (e) {
      toast(errorText(e), "bad");
    }
    setBusy(false);
  };
  const cities = catalog.cities.filter((c) => !form.country || c.country === form.country);
  return (
    <form
      className="space-y-5"
      onSubmit={(e) => {
        e.preventDefault();
        void save();
      }}
    >
      <Panel>
        <h2 className="text-xl font-semibold">Where and how you want to work</h2>
        <div className="mt-4 grid gap-5 md:grid-cols-2">
          <Field label="Country">
            {(ids) => (
              <Select {...ids} value={form.country} onChange={(e) => set({ country: e.target.value, cities: [], work_countries: e.target.value ? [e.target.value] : [] })}>
                <option value="">Any country</option>
                {catalog.countries.map((c) => (
                  <option key={c.code} value={c.code}>
                    {c.name}
                  </option>
                ))}
              </Select>
            )}
          </Field>
          <Field label="Also allowed to work in" hint="Only choose countries where you already have the right to work.">
            {(ids) => (
              <Select {...ids} value="" onChange={(e) => e.target.value && set({ work_countries: [...new Set([...form.work_countries, e.target.value])] })}>
                <option value="">Add a country</option>
                {catalog.countries
                  .filter((c) => c.code !== form.country && !form.work_countries.includes(c.code))
                  .map((c) => (
                    <option key={c.code} value={c.code}>
                      {c.name}
                    </option>
                  ))}
              </Select>
            )}
          </Field>
          <Picked
            label="Other countries where you may work"
            items={form.work_countries.filter((c) => c !== form.country).map((c) => ({ key: c, name: catalog.countries.find((x) => x.code === c)?.name ?? c }))}
            onRemove={(key) => set({ work_countries: form.work_countries.filter((c) => c !== key) })}
          />
          {cities.length > 0 && form.country && (
            <>
              <Field label="Preferred cities (optional)" hint={form.cities.length >= 10 ? "Ten cities is the most you can choose." : undefined}>
                {(ids) => (
                  <Select {...ids} value="" disabled={form.cities.length >= 10} onChange={(e) => e.target.value && set({ cities: [...form.cities, e.target.value] })}>
                    <option value="">{form.cities.length ? "Add another city" : "Any city"}</option>
                    {cities
                      .filter((c) => !form.cities.includes(c.name))
                      .map((c) => (
                        <option key={c.name}>{c.name}</option>
                      ))}
                  </Select>
                )}
              </Field>
              <Picked label="Chosen cities" items={form.cities.map((c) => ({ key: c, name: c }))} onRemove={(key) => set({ cities: form.cities.filter((c) => c !== key) })} />
            </>
          )}
          <div>
            <p className="mb-1.5 text-sm font-medium">Work style</p>
            <Chips
              label="Work style"
              multiple
              value={form.arrangements}
              onChange={(arrangements) => set({ arrangements })}
              options={[
                { value: "remote", label: "Remote" },
                { value: "hybrid", label: "Hybrid" },
                { value: "onsite", label: "Onsite" },
              ]}
            />
          </div>
          <Field label={`Lowest yearly pay you would accept${form.salary_currency ? ` (${form.salary_currency})` : ""}`} hint="Used only when a listing states pay in the same currency.">
            {(ids) => <Input {...ids} type="number" min={0} value={form.salary_min ?? ""} onChange={(e) => set({ salary_min: e.target.value ? Number(e.target.value) : null })} placeholder="Optional" />}
          </Field>
        </div>
      </Panel>
      <Panel id="study">
        <h2 className="text-xl font-semibold">Your study time</h2>
        <div className="mt-4 grid gap-5 md:grid-cols-2">
          <Field label={`Time on a study day: ${minutesText(form.minutes_per_day)}`} hint={`${Math.round((form.minutes_per_day * form.study_days.length) / 6) / 10} hours a week`}>
            {(ids) => <input {...ids} type="range" min={15} max={300} step={15} value={form.minutes_per_day} onChange={(e) => set({ minutes_per_day: Number(e.target.value) })} className="accent-solar h-11 w-full" />}
          </Field>
          <Field label="Best time">
            {(ids) => (
              <Select {...ids} value={form.preferred_time} onChange={(e) => set({ preferred_time: e.target.value })}>
                <option value="morning">Morning</option>
                <option value="afternoon">Afternoon</option>
                <option value="evening">Evening</option>
                <option value="night">Night</option>
              </Select>
            )}
          </Field>
          <div>
            <p className="mb-1.5 text-sm font-medium">Study days</p>
            <Chips label="Study days" multiple value={form.study_days} onChange={(days) => days.length && set({ study_days: [...days].sort(), revision_day: days.includes(form.revision_day ?? -1) ? form.revision_day : null })} options={DAYS} />
          </div>
          <Field label="Weekly revision">
            {(ids) => (
              <Select {...ids} value={form.revision_day ?? ""} onChange={(e) => set({ revision_day: e.target.value === "" ? null : Number(e.target.value) })}>
                <option value="">No revision session</option>
                {DAYS.filter((d) => form.study_days.includes(d.value)).map((d) => (
                  <option key={d.value} value={d.value}>
                    {d.label}
                  </option>
                ))}
              </Select>
            )}
          </Field>
          <Field label="I want to be ready by" hint="Optional. We tell you if the plan does not fit.">
            {(ids) => <Input {...ids} type="date" value={form.target_date ?? ""} onChange={(e) => set({ target_date: e.target.value || null })} />}
          </Field>
          <Field label="Days I cannot study" hint={form.blocked_dates.length ? "Choose a date again to remove it." : "For exams, travel or family."}>
            {(ids) => (
              <>
                <Input
                  {...ids}
                  type="date"
                  value=""
                  onChange={(e) => e.target.value && set({ blocked_dates: form.blocked_dates.includes(e.target.value) ? form.blocked_dates.filter((d) => d !== e.target.value) : [...form.blocked_dates, e.target.value].sort() })}
                />
                {form.blocked_dates.length > 0 && <span className="mt-2 block text-sm">{form.blocked_dates.join(", ")}</span>}
              </>
            )}
          </Field>
        </div>
      </Panel>
      <Button type="submit" busy={busy}>
        Save settings
      </Button>
    </form>
  );
}

function Account() {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [error, setError] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [password, setPassword] = useState("");
  const [deleteError, setDeleteError] = useState("");
  const toast = useToast();
  const router = useRouter();
  const change = async () => {
    setError("");
    try {
      await api("/auth/password", { body: { current, new: next } });
      setCurrent("");
      setNext("");
      toast("Password changed. Other devices were signed out.");
    } catch (e) {
      setError(errorText(e));
    }
  };
  const remove = async () => {
    setDeleteError("");
    try {
      await api("/auth/delete-account", { body: { password } });
      router.push("/");
      await resetData();
    } catch (e) {
      setDeleteError(errorText(e));
    }
  };
  return (
    <>
      <Panel>
        <h2 className="text-xl font-semibold">Password</h2>
        <form
          className="mt-4 grid items-start gap-4 md:grid-cols-2"
          onSubmit={(e) => {
            e.preventDefault();
            void change();
          }}
        >
          <Field label="Current password">{(ids) => <Input {...ids} type="password" autoComplete="current-password" value={current} onChange={(e) => setCurrent(e.target.value)} />}</Field>
          <Field label="New password" hint="At least 10 characters" error={error}>
            {(ids) => <Input {...ids} type="password" autoComplete="new-password" value={next} onChange={(e) => setNext(e.target.value)} />}
          </Field>
          <div>
            <Button type="submit" look="outline" disabled={!current || next.length < 10}>
              Change password
            </Button>
          </div>
        </form>
      </Panel>
      <Panel>
        <h2 className="text-xl font-semibold">Your data</h2>
        <p className="text-muted mt-1">Download everything stored about you, or remove it all.</p>
        <div className="mt-4 flex flex-wrap gap-2.5">
          <a href="/api/v1/export" download="careerforge-data.json" className={buttonClass("outline")}>
            Download my data
          </a>
          <Button look="danger" onClick={() => setDeleting(true)}>
            Delete my account
          </Button>
        </div>
      </Panel>
      <Dialog
        open={deleting}
        onClose={() => setDeleting(false)}
        title="Delete your account?"
        footer={
          <>
            <Button look="quiet" onClick={() => setDeleting(false)}>
              Keep my account
            </Button>
            <Button look="danger" disabled={!password} onClick={remove}>
              Delete everything
            </Button>
          </>
        }
      >
        <p className="text-muted mb-4">Your profile, documents, plan, interviews and applications are removed for good. This cannot be undone.</p>
        <Field label="Your password" error={deleteError}>
          {(ids) => <Input {...ids} type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />}
        </Field>
      </Dialog>
    </>
  );
}

function SettingsContent() {
  const { data: profile, error, reload } = useData<Profile>("/profile");
  const { data: catalog } = useData<Catalog>("/catalog");
  if (error && !profile) return <ErrorState message={error.message} retry={reload} />;
  if (!profile || !catalog) return <Loading />;
  return (
    <div className="max-w-4xl space-y-5">
      <PageHeader title="Settings" />
      <Preferences profile={profile} catalog={catalog} />
      <Account />
    </div>
  );
}

export default function SettingsPage() {
  return (
    <Private needsProfile={false}>
      <SettingsContent />
    </Private>
  );
}
