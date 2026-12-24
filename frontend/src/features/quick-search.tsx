"use client";

import clsx from "clsx";
import { BookOpen, Briefcase, Building2, CornerDownLeft, Search, type LucideIcon } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import type { Catalog, CompanyCard, JobPage } from "@/lib/types";
import { useData } from "@/lib/use-data";

interface Hit {
  group: string;
  title: string;
  note?: string;
  href: string;
  icon: LucideIcon;
}

/** One place to find any page, job, company or topic. Opens with Ctrl K, Cmd K or the search button. */
export function QuickSearch({ open, onClose, pages }: { open: boolean; onClose: () => void; pages: { href: string; label: string; icon: LucideIcon }[] }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (open && !dialog.current?.open) dialog.current?.showModal();
    if (!open && dialog.current?.open) dialog.current.close();
  }, [open]);
  return (
    <dialog
      ref={dialog}
      aria-label="Search everything"
      onClose={onClose}
      onClick={(e) => e.target === dialog.current && onClose()}
      className="neon text-soft backdrop:bg-void/80 mx-auto mt-[12dvh] mb-auto max-h-[70dvh] w-[min(40rem,calc(100vw-2rem))] overflow-hidden rounded-3xl p-0 backdrop:backdrop-blur-sm"
    >
      {open && <Results onClose={onClose} pages={pages} />}
    </dialog>
  );
}

function Results({ onClose, pages }: { onClose: () => void; pages: { href: string; label: string; icon: LucideIcon }[] }) {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [found, setFound] = useState<{ query: string; hits: Hit[] }>({ query: "", hits: [] });
  const [active, setActive] = useState(0);
  const { data: catalog } = useData<Catalog>("/catalog");
  const list = useRef<HTMLUListElement>(null);
  const text = query.trim().toLowerCase();

  useEffect(() => {
    if (text.length < 2) return;
    let current = true;
    const timer = setTimeout(async () => {
      const q = encodeURIComponent(text);
      const [jobs, companies] = await Promise.all([api<JobPage>(`/jobs?q=${q}`).catch(() => null), api<CompanyCard[]>(`/companies?q=${q}`).catch(() => null)]);
      if (!current) return;
      setFound({
        query: text,
        hits: [
          ...(companies ?? []).slice(0, 3).map((c) => ({ group: "Companies", title: c.name, note: c.industry, href: `/companies/${c.slug}`, icon: Building2 })),
          ...(jobs?.items ?? []).slice(0, 5).map((j) => ({ group: "Open jobs", title: j.title, note: j.company.name, href: `/jobs/${j.id}`, icon: Briefcase })),
        ],
      });
    }, 180);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [text]);

  const hits: Hit[] = [
    ...pages.filter((p) => p.label.toLowerCase().includes(text)).map((p) => ({ group: "Pages", title: p.label, href: p.href, icon: p.icon })),
    ...(text.length > 1
      ? (catalog?.skills ?? [])
          .filter((s) => s.name.toLowerCase().includes(text) || s.aliases.some((a) => a.toLowerCase() === text))
          .slice(0, 4)
          .map((s) => ({ group: "Topics", title: s.name, href: `/learn/${s.key}`, icon: BookOpen }))
      : []),
    ...(text.length > 1 ? found.hits : []),
  ];
  const index = Math.min(active, Math.max(0, hits.length - 1));
  const go = (hit?: Hit) => {
    if (!hit) return;
    onClose();
    router.push(hit.href);
  };
  const move = (step: number) => {
    const next = (index + step + hits.length) % Math.max(1, hits.length);
    setActive(next);
    list.current?.querySelector(`#hit-${next}`)?.scrollIntoView({ block: "nearest" });
  };
  return (
    <div className="flex max-h-[70dvh] flex-col">
      <div className="border-line flex items-center gap-3 border-b px-5">
        <Search className="text-solar size-5 shrink-0" aria-hidden />
        <input
          autoFocus
          role="combobox"
          aria-label="Search pages, jobs, companies and topics"
          aria-expanded
          aria-controls="hits"
          aria-activedescendant={hits[index] ? `hit-${index}` : undefined}
          placeholder="Search pages, jobs, companies and topics"
          className="placeholder:text-muted min-h-16 flex-1 bg-transparent text-lg outline-none"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setActive(0);
          }}
          onKeyDown={(e) => {
            if (e.key === "ArrowDown") move(1);
            else if (e.key === "ArrowUp") move(-1);
            else if (e.key === "Enter") go(hits[index]);
            else return;
            e.preventDefault();
          }}
        />
        {text.length > 1 && found.query !== text && <span className="orbiter size-5 shrink-0" aria-hidden />}
      </div>
      <ul ref={list} id="hits" role="listbox" aria-label="Results" className="overflow-y-auto p-2.5">
        {hits.map((hit, i) => (
          <li key={hit.href + hit.group} role="presentation">
            {hits[i - 1]?.group !== hit.group && (
              <p role="presentation" className="text-muted px-3 pt-3 pb-1.5 text-sm">
                {hit.group}
              </p>
            )}
            <div
              id={`hit-${i}`}
              role="option"
              aria-selected={i === index}
              onClick={() => go(hit)}
              onPointerMove={() => i !== index && setActive(i)}
              className={clsx("flex min-h-12 cursor-pointer items-center gap-3 rounded-xl px-3 transition-[background,padding] duration-200", i === index ? "from-infrared/30 to-violet/20 bg-linear-to-r pl-5" : "")}
            >
              <hit.icon className={clsx("size-4.5 shrink-0", i === index ? "text-solar" : "text-violet")} aria-hidden />
              <span className="min-w-0 flex-1 truncate font-medium">
                {hit.title} {hit.note && <span className="text-muted font-normal">{hit.note}</span>}
              </span>
              {i === index && <CornerDownLeft className="text-muted size-4" aria-hidden />}
            </div>
          </li>
        ))}
      </ul>
      {!hits.length && <p className="text-muted px-6 pb-6">{found.query === text ? "Nothing found. Try a shorter word." : "Searching"}</p>}
    </div>
  );
}
