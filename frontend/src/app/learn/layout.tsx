"use client";

import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { Tabs } from "@/components/ui/tabs";
import { Private } from "@/features/private";

const TABS = [
  { key: "/learn", href: "/learn", label: "My plan" },
  { key: "/learn/planner", href: "/learn/planner", label: "Weekly planner" },
  { key: "/learn/gaps", href: "/learn/gaps", label: "Skill gaps" },
  { key: "/learn/mistakes", href: "/learn/mistakes", label: "My mistakes" },
];

export default function LearnLayout({ children }: { children: ReactNode }) {
  const path = usePathname();
  return (
    <Private>
      {TABS.some((t) => t.key === path) && <Tabs label="Learning" items={TABS} current={path} />}
      <div key={path} className="animate-rise">
        {children}
      </div>
    </Private>
  );
}
