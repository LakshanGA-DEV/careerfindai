"use client";

import clsx from "clsx";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { Private } from "@/features/private";

const TABS = [
  { href: "/learn", label: "My plan" },
  { href: "/learn/planner", label: "Weekly planner" },
  { href: "/learn/gaps", label: "Skill gaps" },
];

export default function LearnLayout({ children }: { children: ReactNode }) {
  const path = usePathname();
  const isTab = TABS.some((t) => t.href === path);
  return (
    <Private>
      {isTab && (
        <nav aria-label="Learning" className="border-line mb-6 flex gap-1 overflow-x-auto border-b">
          {TABS.map((t) => (
            <Link
              key={t.href}
              href={t.href}
              aria-current={path === t.href ? "page" : undefined}
              className={clsx("-mb-px min-h-11 border-b-2 px-4 py-2.5 font-medium whitespace-nowrap", path === t.href ? "border-solar text-soft" : "text-muted hover:text-soft border-transparent")}
            >
              {t.label}
            </Link>
          ))}
        </nav>
      )}
      {children}
    </Private>
  );
}
