"use client";

import { FileText, Trash2, Upload } from "lucide-react";
import { useState } from "react";
import { Badge, Button, Panel } from "@/components/ui/basics";
import { Check, Input, Select } from "@/components/ui/form";
import { Confirm, Dialog, useToast } from "@/components/ui/overlay";
import { api, errorText } from "@/lib/api";
import { shortDate } from "@/lib/format";
import type { DocumentRecord, Profile } from "@/lib/types";
import { refresh, useData } from "@/lib/use-data";

const LEVELS = ["Beginner", "Intermediate", "Advanced", "Expert"];

/** Shows what was read from a document. Only ticked rows are added to the profile. */
function Review({ document, profile, onClose }: { document: DocumentRecord; profile: Profile; onClose: () => void }) {
  const known = new Set(profile.skills.map((s) => s.skill));
  const [skills, setSkills] = useState<Record<string, number>>(() => Object.fromEntries(document.extraction.skills.map((s) => [s.skill, s.confidence >= 0.7 ? 1 : 0])));
  const [projects, setProjects] = useState<string[]>(() => document.extraction.projects.map((p) => p.title));
  const work = document.extraction.periods.filter((p) => p.title && p.months);
  const [months, setMonths] = useState<Record<string, number>>(() => Object.fromEntries(work.map((p) => [p.text, profile.experiences.some((e) => e.title.toLowerCase() === p.title?.toLowerCase()) ? 0 : (p.months ?? 0)])));
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const confirm = async () => {
    setBusy(true);
    try {
      await api(`/profile/documents/${document.id}/confirm`, {
        body: {
          skills: Object.entries(skills)
            .filter(([, level]) => level > 0)
            .map(([skill, level]) => ({ skill, level })),
          projects: document.extraction.projects.filter((p) => projects.includes(p.title)),
          experiences: work.filter((p) => (months[p.text] ?? 0) > 0).map((p) => ({ kind: p.kind, title: p.title, organisation: p.organisation ?? "", months: months[p.text] })),
        },
      });
      await refresh("/profile", "/dashboard", "/matches", "/skill-gaps");
      toast("Added to your profile.");
      onClose();
    } catch (e) {
      toast(errorText(e), "bad");
      setBusy(false);
    }
  };
  return (
    <Dialog
      open
      onClose={onClose}
      title="Check what we found"
      footer={
        <>
          <Button look="quiet" onClick={onClose}>
            Not now
          </Button>
          <Button busy={busy} onClick={confirm}>
            Add to my profile
          </Button>
        </>
      }
    >
      <p className="text-muted">Untick anything that is wrong and set your real level. A mention in a resume does not show how well you know something, so everything starts at Beginner.</p>
      <h3 className="mt-5 mb-1 font-semibold">Skills</h3>
      {document.extraction.skills.length === 0 && <p className="text-muted">No known skills were found.</p>}
      <ul className="divide-line/50 divide-y">
        {document.extraction.skills.map((s) => (
          <li key={s.skill} className="py-2">
            <div className="flex items-center gap-3">
              <Check
                className="min-w-0 flex-1 !py-1"
                checked={(skills[s.skill] ?? 0) > 0}
                onChange={(e) => setSkills({ ...skills, [s.skill]: e.target.checked ? 1 : 0 })}
                label={
                  <>
                    {s.name} {known.has(s.skill) && <span className="text-muted text-sm">(on your profile, level stays)</span>}
                  </>
                }
              />
              {(skills[s.skill] ?? 0) > 0 && !known.has(s.skill) && (
                <span className="w-40">
                  <Select aria-label={`Level for ${s.name}`} className="!min-h-10 !py-1.5 text-sm" value={skills[s.skill]} onChange={(e) => setSkills({ ...skills, [s.skill]: Number(e.target.value) })}>
                    {LEVELS.map((name, i) => (
                      <option key={name} value={i + 1}>
                        {name}
                      </option>
                    ))}
                  </Select>
                </span>
              )}
            </div>
            <p className="text-muted ml-8 line-clamp-2 text-sm">
              {s.used_in_work ? "Used in your work: " : "Listed: "}
              {s.context}
            </p>
          </li>
        ))}
      </ul>
      {document.extraction.projects.length > 0 && (
        <>
          <h3 className="mt-5 mb-1 font-semibold">Projects</h3>
          {document.extraction.projects.map((p) => (
            <Check key={p.title} checked={projects.includes(p.title)} onChange={(e) => setProjects(e.target.checked ? [...projects, p.title] : projects.filter((t) => t !== p.title))} label={p.title} />
          ))}
        </>
      )}
      {work.length > 0 && (
        <>
          <h3 className="mt-5 mb-1 font-semibold">Work and internships</h3>
          <p className="text-muted text-sm">The length was worked out from the dates. Correct it if it is wrong.</p>
          {work.map((p) => (
            <div key={p.text} className="flex items-center gap-3">
              <Check
                className="min-w-0 flex-1"
                checked={(months[p.text] ?? 0) > 0}
                onChange={(e) => setMonths({ ...months, [p.text]: e.target.checked ? (p.months ?? 1) : 0 })}
                label={
                  <>
                    {p.title}
                    <span className="text-muted block text-sm">{[p.organisation, p.kind === "internship" ? "Internship" : "Full-time work"].filter(Boolean).join(", ")}</span>
                  </>
                }
              />
              {(months[p.text] ?? 0) > 0 && (
                <span className="flex w-34 items-center gap-2 text-sm">
                  <Input type="number" min={1} max={720} aria-label={`Months for ${p.title}`} className="!min-h-10 !py-1.5 text-sm" value={months[p.text]} onChange={(e) => setMonths({ ...months, [p.text]: Math.min(720, Math.max(1, Math.round(Number(e.target.value)) || 1)) })} />
                  months
                </span>
              )}
            </div>
          ))}
        </>
      )}
      {(document.extraction.periods.length > work.length || document.extraction.certifications.length > 0) && (
        <>
          <h3 className="mt-5 mb-1 font-semibold">Also found</h3>
          <p className="text-muted text-sm">Add these yourself if they matter, so dates and lengths are right.</p>
          <ul className="mt-1.5 list-disc space-y-1 pl-5 text-sm">
            {[...document.extraction.periods.filter((p) => !work.includes(p)).map((p) => p.text), ...document.extraction.certifications].map((t) => (
              <li key={t}>{t}</li>
            ))}
          </ul>
        </>
      )}
    </Dialog>
  );
}

export function Documents({ profile, reviewOnUpload = true }: { profile: Profile; reviewOnUpload?: boolean }) {
  const { data } = useData<DocumentRecord[]>("/profile/documents");
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [review, setReview] = useState<DocumentRecord | null>(null);
  const [removing, setRemoving] = useState<DocumentRecord | null>(null);
  const agreed = consent || profile.resume_consent;
  const upload = async (file: File) => {
    setError("");
    if (file.size > 5 * 1024 * 1024) return setError("Please choose a file smaller than 5 MB.");
    setBusy(true);
    const form = new FormData();
    form.append("file", file);
    try {
      const document = await api<DocumentRecord>("/profile/documents?consent=true", { form });
      await refresh("/profile");
      if (reviewOnUpload) setReview(document);
    } catch (e) {
      setError(errorText(e));
    }
    setBusy(false);
  };
  const remove = async () => {
    if (!removing) return;
    try {
      await api(`/profile/documents/${removing.id}`, { method: "DELETE" });
      await refresh("/profile/documents");
    } catch (e) {
      setError(errorText(e));
    }
    setRemoving(null);
  };
  return (
    <Panel>
      <h2 className="text-xl font-semibold">Resume</h2>
      <p className="text-muted mt-1">Optional. Upload a PDF or Word file and we suggest skills and projects for you to confirm.</p>
      {!profile.resume_consent && <Check className="mt-3" checked={consent} onChange={(e) => setConsent(e.target.checked)} label="I agree that my document is stored privately and read to suggest skills. I can delete it at any time." />}
      <label
        className={`mt-3 inline-flex min-h-11 items-center gap-2 rounded-full border px-5 font-medium transition ${agreed && !busy ? "border-violet/50 bg-violet/10 hover:border-violet cursor-pointer" : "border-line text-muted cursor-not-allowed"} has-focus-visible:outline-solar has-focus-visible:outline-2`}
      >
        <Upload className="size-4.5" aria-hidden /> {busy ? "Reading your file" : "Choose a file"}
        <input
          type="file"
          className="sr-only"
          accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          disabled={!agreed || busy}
          onChange={(e) => {
            const file = e.target.files?.[0];
            e.target.value = "";
            if (file) void upload(file);
          }}
        />
      </label>
      {error && (
        <p role="alert" className="mt-3 text-[#ff8fa3]">
          {error}
        </p>
      )}
      {data && data.length > 0 && (
        <ul className="divide-line/60 mt-4 divide-y">
          {data.map((d) => (
            <li key={d.id} className="flex flex-wrap items-center gap-3 py-3">
              <FileText className="text-violet size-5" aria-hidden />
              <span className="min-w-40 flex-1">
                <a href={`/api/v1/profile/documents/${d.id}/file`} className="font-medium break-all hover:underline">
                  {d.filename}
                </a>
                <span className="text-muted block text-sm">{shortDate(d.uploaded_at)}</span>
              </span>
              {d.confirmed && <Badge tone="good">Reviewed</Badge>}
              <Button look="quiet" size="sm" onClick={() => setReview(d)}>
                {d.confirmed ? "Review again" : "Review"}
              </Button>
              <Button look="quiet" size="sm" aria-label={`Delete ${d.filename}`} onClick={() => setRemoving(d)}>
                <Trash2 className="size-4" aria-hidden />
              </Button>
            </li>
          ))}
        </ul>
      )}
      {review && <Review document={review} profile={profile} onClose={() => setReview(null)} />}
      <Confirm open={Boolean(removing)} onClose={() => setRemoving(null)} onConfirm={remove} title="Delete this document?" action="Delete file">
        The file and its text are removed. Skills you confirmed stay on your profile.
      </Confirm>
    </Panel>
  );
}
