"use client";

import { ErrorState } from "@/components/ui/basics";

export default function PageError({ reset }: { error: Error; reset: () => void }) {
  return <ErrorState message="This page ran into a problem. Your saved data is safe." retry={reset} />;
}
