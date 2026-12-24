"use client";

import { ArrowRight, Target } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button, ErrorState, Neon, Skeleton } from "@/components/ui/basics";
import { Field, Select, SkillPicker } from "@/components/ui/form";
import { api, errorText } from "@/lib/api";
import { clearDraft, guessCountry, saveDraft, type Draft } from "@/lib/draft";
import type { Catalog, Me } from "@/lib/types";
import { refresh, useData } from "@/lib/use-data";

export const START_LEVEL = 2;

export async function submitDraft(draft: Draft) {
  await api("/profile/quick-start", { body: { role: draft.role, experience: draft.experience, country: draft.country, skills: draft.skills.map((skill) => ({ skill, level: START_LEVEL })) } });
  clearDraft();
}

export function QuickStart({ me }: { me: Me | null }) {
  const { data: catalog, error, reload } = useData<Catalog>("/catalog");
  if (error && !catalog) return <ErrorState message={error.message} retry={reload} />;
  if (!catalog) return <Skeleton className="h-52" />;
  return <QuickStartForm me={me} catalog={catalog} />;
}

export function QuickStartForm({ me, catalog }: { me: Me | null; catalog: Catalog }) {
  const router = useRouter();
  const [draft, setDraft] = useState<Draft>(() => ({ role: "", experience: "", skills: [], country: guessCountry() }));
  const [errors, setErrors] = useState<Partial<Record<keyof Draft | "form", string>>>({});
  const [busy, setBusy] = useState(false);
  const set = (change: Partial<Draft>) => {
    setDraft((d) => ({ ...d, ...change }));
    setErrors({});
  };
  const submit = async () => {
    const problems: typeof errors = {};
    if (!draft.role) problems.role = "Choose the role you want";
    if (!draft.experience) problems.experience = "Choose your experience";
    if (!draft.skills.length) problems.skills = "Add at least one skill you know";
    if (Object.keys(problems).length) return setErrors(problems);
    if (!me) {
      saveDraft(draft);
      return router.push("/signup?next=/match");
    }
    setBusy(true);
    try {
      await submitDraft(draft);
      router.push("/match");
      void refresh("/auth/me", "/dashboard", "/matches", "/profile");
    } catch (error) {
      setErrors({ form: errorText(error) });
      setBusy(false);
    }
  };
  return (
    <Neon className="neon-live relative p-5 sm:p-7">
      <form
        noValidate
        onSubmit={(e) => {
          e.preventDefault();
          void submit();
        }}
      >
        <div className="mb-5 flex items-center gap-4">
          <Target className="text-solar size-11 shrink-0 drop-shadow-[0_0_10px_rgb(255_120_30/0.7)]" aria-hidden />
          <div>
            <h2 className="text-2xl font-semibold">Tell us about you</h2>
            <p className="text-muted">We will find the right companies, skills and learning path for your goal.</p>
          </div>
        </div>
        <div className="grid items-start gap-4 md:grid-cols-2 xl:grid-cols-[1.25fr_0.85fr_1.5fr_auto]">
          <Field label="Target role" error={errors.role}>
            {(ids) => (
              <Select {...ids} value={draft.role} onChange={(e) => set({ role: e.target.value })}>
                <option value="">Choose a role</option>
                {catalog.roles.map((r) => (
                  <option key={r.key} value={r.key}>
                    {r.title}
                  </option>
                ))}
              </Select>
            )}
          </Field>
          <Field label="Experience" error={errors.experience}>
            {(ids) => (
              <Select {...ids} value={draft.experience} onChange={(e) => set({ experience: e.target.value })}>
                <option value="">Choose one</option>
                {catalog.experience.map((x) => (
                  <option key={x.key} value={x.key}>
                    {x.name}
                  </option>
                ))}
              </Select>
            )}
          </Field>
          <Field label="Your tech stack" error={errors.skills} className="md:col-span-2 xl:col-span-1">
            {(ids) => <SkillPicker id={ids.id} skills={catalog.skills} value={draft.skills} onChange={(skills) => set({ skills })} invalid={Boolean(errors.skills)} />}
          </Field>
          <Button type="submit" size="lg" busy={busy} className="w-full md:col-span-2 xl:col-span-1 xl:mt-6.5 xl:w-auto">
            Find My Path <ArrowRight className="size-5" aria-hidden />
          </Button>
        </div>
        <label className="text-muted mt-4 flex flex-wrap items-center gap-2 text-sm">
          Look for jobs open in
          <span className="w-52">
            <Select className="!min-h-10 !py-1.5 text-sm" value={draft.country} onChange={(e) => set({ country: e.target.value })}>
              <option value="">Any country</option>
              {catalog.countries.map((c) => (
                <option key={c.code} value={c.code}>
                  {c.name}
                </option>
              ))}
            </Select>
          </span>
        </label>
        {errors.form && (
          <p role="alert" className="mt-4 text-[#ff8fa3]">
            {errors.form}
          </p>
        )}
      </form>
    </Neon>
  );
}
