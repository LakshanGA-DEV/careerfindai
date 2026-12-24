"use client";

import clsx from "clsx";
import { ChevronDown, Search, X } from "lucide-react";
import { useId, useMemo, useRef, useState, type ComponentProps, type ReactNode } from "react";
import type { Catalog } from "@/lib/types";

export function Field({ label, hint, error, children, className }: { label: string; hint?: ReactNode; error?: string; children: (ids: { id: string; "aria-describedby"?: string; "aria-invalid"?: boolean }) => ReactNode; className?: string }) {
  const id = useId();
  const described = error ? `${id}-error` : hint ? `${id}-hint` : undefined;
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium">
        {label}
      </label>
      {children({ id, "aria-describedby": described, "aria-invalid": error ? true : undefined })}
      {error ? (
        <p id={`${id}-error`} role="alert" className="mt-1.5 text-sm text-[#ff8fa3]">
          {error}
        </p>
      ) : (
        hint && (
          <p id={`${id}-hint`} className="text-muted mt-1.5 text-sm">
            {hint}
          </p>
        )
      )}
    </div>
  );
}

export function Input({ className, ...rest }: ComponentProps<"input">) {
  return <input className={clsx("field", className)} {...rest} />;
}

export function Textarea({ className, ...rest }: ComponentProps<"textarea">) {
  return <textarea className={clsx("field min-h-28 resize-y leading-relaxed", className)} {...rest} />;
}

export function Select({ className, children, ...rest }: ComponentProps<"select">) {
  return (
    <div className="relative">
      <select className={clsx("field appearance-none pr-10", className)} {...rest}>
        {children}
      </select>
      <ChevronDown className="text-muted pointer-events-none absolute top-1/2 right-3.5 size-4 -translate-y-1/2" aria-hidden />
    </div>
  );
}

export function Check({ label, className, ...rest }: Omit<ComponentProps<"input">, "type"> & { label: ReactNode }) {
  return (
    <label className={clsx("flex min-h-11 cursor-pointer items-start gap-3 py-2", className)}>
      <input type="checkbox" className="accent-solar mt-0.5 size-5 shrink-0" {...rest} />
      <span>{label}</span>
    </label>
  );
}

/** A row of options where one or several can be on. */
export function Chips<T extends string | number>({ label, options, value, onChange, multiple }: { label: string; options: { value: T; label: string }[]; value: T[]; onChange: (value: T[]) => void; multiple?: boolean }) {
  return (
    <div role="group" aria-label={label} className="flex flex-wrap gap-2">
      {options.map((option) => {
        const on = value.includes(option.value);
        return (
          <button
            key={option.value}
            type="button"
            aria-pressed={on}
            onClick={() => onChange(multiple ? (on ? value.filter((v) => v !== option.value) : [...value, option.value]) : [option.value])}
            className={clsx(
              "press min-h-11 rounded-full border px-4 text-sm font-medium transition duration-200 sm:min-h-10",
              on ? "border-solar/80 bg-solar/15 text-solar scale-[1.04] shadow-[0_0_20px_-4px_var(--color-molten)]" : "border-line text-muted hover:border-violet/70 hover:text-soft hover:-translate-y-0.5",
            )}
          >
            {option.label}
          </button>
        );
      })}
    </div>
  );
}

/** Search the skill catalogue by name or alias and collect chips. Works with keyboard and touch. */
export function SkillPicker({ id, skills, value, onChange, placeholder = "Type a skill, such as Python", invalid }: { id?: string; skills: Catalog["skills"]; value: string[]; onChange: (keys: string[]) => void; placeholder?: string; invalid?: boolean }) {
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const [open, setOpen] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const listId = useId();
  const names = useMemo(() => new Map(skills.map((s) => [s.key, s.name])), [skills]);
  const matches = useMemo(() => {
    const wanted = query.trim().toLowerCase();
    if (!wanted) return [];
    const rank = (s: Catalog["skills"][number]) => {
      const all = [s.name, ...s.aliases].map((n) => n.toLowerCase());
      if (all.includes(wanted)) return 0;
      if (all.some((n) => n.startsWith(wanted))) return 1;
      return all.some((n) => n.includes(wanted)) ? 2 : 9;
    };
    return skills
      .filter((s) => !value.includes(s.key) && rank(s) < 9)
      .sort((a, b) => rank(a) - rank(b) || a.name.localeCompare(b.name))
      .slice(0, 7);
  }, [query, skills, value]);
  const add = (key: string) => {
    onChange([...value, key]);
    setQuery("");
    setActive(0);
    input.current?.focus();
  };
  const showList = open && query.trim().length > 0;
  return (
    <div className="relative">
      <div className={clsx("field flex flex-wrap items-center gap-1.5 !py-1.5 !pr-2 !pl-2.5", invalid && "!border-infrared")} onClick={() => input.current?.focus()}>
        {value.map((key) => (
          <span key={key} className="border-violet/45 bg-violet/15 inline-flex items-center gap-1 rounded-lg border py-1 pr-1 pl-2.5 text-sm">
            {names.get(key) ?? key}
            <button type="button" aria-label={`Remove ${names.get(key) ?? key}`} className="text-muted hover:text-soft grid size-6 place-items-center rounded" onClick={() => onChange(value.filter((k) => k !== key))}>
              <X className="size-3.5" aria-hidden />
            </button>
          </span>
        ))}
        <span className="flex min-w-32 flex-1 items-center gap-2 pl-1">
          {value.length === 0 && <Search className="text-muted size-4 shrink-0" aria-hidden />}
          <input
            ref={input}
            id={id}
            role="combobox"
            aria-expanded={showList}
            aria-controls={listId}
            aria-autocomplete="list"
            aria-activedescendant={showList && matches[active] ? `${listId}-${matches[active].key}` : undefined}
            aria-invalid={invalid || undefined}
            autoComplete="off"
            className="placeholder:text-muted/70 min-h-8 w-full bg-transparent outline-none"
            placeholder={value.length ? "Add another" : placeholder}
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setActive(0);
              setOpen(true);
            }}
            onFocus={() => setOpen(true)}
            onBlur={() => setOpen(false)}
            onKeyDown={(e) => {
              if (e.key === "ArrowDown") {
                e.preventDefault();
                setActive((i) => Math.min(i + 1, matches.length - 1));
              } else if (e.key === "ArrowUp") {
                e.preventDefault();
                setActive((i) => Math.max(i - 1, 0));
              } else if (e.key === "Enter" && query.trim()) {
                e.preventDefault();
                const choice = matches[active];
                if (choice) add(choice.key);
              } else if (e.key === "Escape") {
                setOpen(false);
              } else if (e.key === "Backspace" && !query && value.length) {
                onChange(value.slice(0, -1));
              }
            }}
          />
        </span>
      </div>
      {showList && (
        <ul id={listId} role="listbox" aria-label="Matching skills" className="border-violet/50 bg-raised absolute z-30 mt-1.5 max-h-72 w-full overflow-auto rounded-xl border p-1.5 shadow-2xl">
          {matches.map((skill, i) => (
            <li
              key={skill.key}
              id={`${listId}-${skill.key}`}
              role="option"
              aria-selected={i === active}
              className={clsx("flex min-h-11 cursor-pointer items-center justify-between rounded-lg px-3 text-[15px]", i === active && "bg-violet/25")}
              onMouseEnter={() => setActive(i)}
              onMouseDown={(e) => {
                e.preventDefault();
                add(skill.key);
              }}
            >
              {skill.name}
              <span className="text-muted text-xs">{skill.category.replace("-", " ")}</span>
            </li>
          ))}
          {matches.length === 0 && <li className="text-muted px-3 py-2.5 text-sm">No skill matches that. Try a shorter or more common name.</li>}
        </ul>
      )}
    </div>
  );
}
