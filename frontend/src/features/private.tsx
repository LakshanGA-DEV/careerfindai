"use client";

import { LockKeyhole, Sparkles } from "lucide-react";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { EmptyState, ErrorState, LinkButton, Loading } from "@/components/ui/basics";
import type { Me } from "@/lib/types";
import { useData } from "@/lib/use-data";

/** Shows personal pages only to people who are signed in and have given the three starting answers. */
export function Private({ children, needsProfile = true }: { children: ReactNode; needsProfile?: boolean }) {
  const path = usePathname();
  const { data: me, error, reload } = useData<Me | null>("/auth/me");
  if (error && me === undefined) return <ErrorState message={error.message} retry={reload} />;
  if (me === undefined) return <Loading />;
  if (!me)
    return (
      <EmptyState
        icon={LockKeyhole}
        title="Sign in to see this page"
        action={
          <>
            <LinkButton href={`/signup?next=${encodeURIComponent(path)}`}>Create a free account</LinkButton>
            <LinkButton look="outline" href={`/login?next=${encodeURIComponent(path)}`}>
              Sign in
            </LinkButton>
          </>
        }
      >
        This page is built around your skills and progress. Jobs and companies are open to everyone.
      </EmptyState>
    );
  if (needsProfile && !me.onboarded)
    return (
      <EmptyState icon={Sparkles} title="Tell us about you first" action={<LinkButton href="/">Answer three questions</LinkButton>}>
        Your role, experience and skills are enough to get started.
      </EmptyState>
    );
  return children;
}
