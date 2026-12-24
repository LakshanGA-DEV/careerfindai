"use client";

import clsx from "clsx";
import { CircleAlert, Inbox, LoaderCircle, type LucideIcon } from "lucide-react";
import Link from "next/link";
import { useInView } from "motion/react";
import { useRef, type ComponentProps, type HTMLAttributes, type ReactNode } from "react";
import { CountUp } from "@/components/motion/count-up";
import { Planet } from "@/components/motion/planet";

type Look = "cta" | "outline" | "quiet" | "danger";
type Size = "sm" | "md" | "lg";

const LOOKS: Record<Look, string> = {
  cta: "cta",
  outline: "press inline-flex items-center justify-center gap-2 rounded-full border border-violet/50 bg-violet/10 font-medium text-soft transition hover:border-violet hover:bg-violet/20 hover:shadow-[0_0_24px_-6px_var(--color-violet)]",
  quiet: "press inline-flex items-center justify-center gap-2 rounded-full font-medium text-muted transition hover:bg-raised hover:text-soft",
  danger: "press inline-flex items-center justify-center gap-2 rounded-full border border-infrared/60 bg-infrared/10 font-medium text-soft transition hover:bg-infrared/25",
};
const SIZES: Record<Size, string> = { sm: "min-h-9 px-3.5 text-sm", md: "min-h-11 px-5 text-[15px]", lg: "min-h-13 px-7 text-base" };

export function buttonClass(look: Look = "cta", size: Size = "md", className?: string) {
  return clsx(LOOKS[look], SIZES[size], "disabled:cursor-not-allowed disabled:opacity-55", className);
}

export function Button({ look = "cta", size = "md", busy, className, children, disabled, ...rest }: ComponentProps<"button"> & { look?: Look; size?: Size; busy?: boolean }) {
  return (
    <button type="button" className={buttonClass(look, size, className)} disabled={disabled || busy} aria-busy={busy || undefined} {...rest}>
      {busy && <LoaderCircle className="size-4 animate-spin" aria-hidden />}
      {children}
    </button>
  );
}

export function LinkButton({ look = "cta", size = "md", className, ...rest }: ComponentProps<typeof Link> & { look?: Look; size?: Size }) {
  return <Link className={buttonClass(look, size, className as string)} {...rest} />;
}

export type Tone = "violet" | "solar" | "coral" | "mixed";
const NEON: Record<Tone, string> = { violet: "neon neon-violet", solar: "neon neon-solar", coral: "neon neon-coral", mixed: "neon" };

export function Neon({ tone = "mixed", className, ...rest }: HTMLAttributes<HTMLElement> & { tone?: Tone }) {
  return <section className={clsx(NEON[tone], "rounded-2xl", className)} {...rest} />;
}

export function Panel({ className, ...rest }: HTMLAttributes<HTMLElement>) {
  return <section className={clsx("panel p-5", className)} {...rest} />;
}

export type BadgeTone = "neutral" | "good" | "warn" | "bad" | "violet" | "solar";
const BADGES: Record<BadgeTone, string> = {
  neutral: "border-line bg-raised text-muted",
  good: "border-solar/50 bg-solar/12 text-solar",
  warn: "border-molten/55 bg-molten/12 text-[#ffa873]",
  bad: "border-infrared/55 bg-infrared/12 text-[#ff8fa3]",
  violet: "border-violet/50 bg-violet/12 text-[#dfa0ff]",
  solar: "border-solar/50 bg-solar/12 text-solar",
};

export function Badge({ tone = "neutral", className, ...rest }: HTMLAttributes<HTMLSpanElement> & { tone?: BadgeTone }) {
  return <span className={clsx("inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium whitespace-nowrap", BADGES[tone], className)} {...rest} />;
}

/** Words arrive one after another. The text stays one sentence for screen readers. */
export function Words({ text, start = 0, pace = 1 }: { text: string; start?: number; pace?: number }) {
  return text.split(" ").map((word, i) => (
    <span key={`${word}${i}`}>
      <span className="word" style={{ "--i": start + i * pace } as React.CSSProperties}>
        {word}
      </span>{" "}
    </span>
  ));
}

export function PageHeader({ title, lead, action }: { title: string; lead?: ReactNode; action?: ReactNode }) {
  return (
    <header className="relative isolate mb-7 flex flex-wrap items-end justify-between gap-x-6 gap-y-4 pt-4 sm:pt-9 sm:pb-3">
      <Planet />
      <div className="min-w-0">
        <h1 className="text-4xl font-semibold sm:text-5xl">
          <Words text={title} />
        </h1>
        {lead && <div className="text-muted mt-3 max-w-2xl text-[1.05rem]">{lead}</div>}
      </div>
      {action && <div className="flex flex-wrap gap-2">{action}</div>}
    </header>
  );
}

export function ProgressBar({ value, label, className }: { value: number; label: string; className?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const visible = useInView(ref, { once: true });
  const safe = Math.max(0, Math.min(100, value));
  return (
    <div ref={ref} role="progressbar" aria-label={label} aria-valuenow={safe} aria-valuemin={0} aria-valuemax={100} className={clsx("bg-line/70 h-2.5 overflow-hidden rounded-full", className)}>
      <div
        className="from-solar via-molten to-infrared bar-light relative h-full overflow-hidden rounded-full bg-linear-to-r shadow-[0_0_16px_var(--color-molten)] transition-[width] duration-[1200ms] ease-[cubic-bezier(0.16,1,0.3,1)]"
        style={{ width: visible ? `${safe}%` : 0 }}
      />
    </div>
  );
}

export function Ring({ value, size = 64, label }: { value: number; size?: number; label: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const visible = useInView(ref, { once: true });
  const radius = 26;
  const length = 2 * Math.PI * radius;
  const [color, light] = value >= 70 ? ["var(--color-solar)", "#fff1c2"] : value >= 50 ? ["var(--color-molten)", "var(--color-solar)"] : ["var(--color-coral)", "var(--color-violet)"];
  const angle = (value / 100) * 2 * Math.PI;
  return (
    <div ref={ref} className="relative shrink-0" style={{ width: size, height: size }} role="img" aria-label={`${label}: ${value} out of 100`}>
      <svg viewBox="0 0 64 64" className="overflow-visible" aria-hidden>
        <circle cx="32" cy="32" r={radius} fill="none" stroke="var(--color-line)" strokeWidth="5" />
        <g transform="rotate(-90 32 32)">
          <circle
            cx="32"
            cy="32"
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth="5"
            strokeLinecap="round"
            strokeDasharray={length}
            strokeDashoffset={visible ? length * (1 - value / 100) : length}
            className="transition-[stroke-dashoffset] duration-[1300ms] ease-[cubic-bezier(0.16,1,0.3,1)]"
            style={{ filter: `drop-shadow(0 0 4px ${color})` }}
          />
          <circle cx={32 + radius * Math.cos(angle)} cy={32 + radius * Math.sin(angle)} r="3.4" fill={light} className="transition-opacity delay-700 duration-500" style={{ opacity: visible ? 1 : 0, filter: `drop-shadow(0 0 3px ${light})` }} />
        </g>
      </svg>
      <span className="font-display absolute inset-0 grid place-items-center font-semibold" style={{ fontSize: size * 0.3 }} aria-hidden>
        <CountUp value={value} />
      </span>
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={clsx("shimmer rounded-2xl", className)} aria-hidden />;
}

export function Loading({ rows = 3, label = "Loading" }: { rows?: number; label?: string }) {
  return (
    <div role="status" className="space-y-3">
      <div className="flex items-center gap-4 py-3">
        <span className="orbiter size-9" aria-hidden />
        <span className="text-muted">{label}</span>
      </div>
      {Array.from({ length: rows }, (_, i) => (
        <Skeleton key={i} className="h-24" />
      ))}
    </div>
  );
}

export function EmptyState({ icon: Icon = Inbox, title, children, action }: { icon?: LucideIcon; title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="panel flex flex-col items-center px-6 py-12 text-center">
      <span className="relative mb-5 grid size-20 place-items-center" aria-hidden>
        <span className="orbiter absolute inset-0" style={{ animationDuration: "6s" }} />
        <Icon className="text-violet size-9 drop-shadow-[0_0_12px_var(--color-violet)]" />
      </span>
      <h2 className="text-xl font-semibold">{title}</h2>
      {children && <div className="text-muted mt-2 max-w-md">{children}</div>}
      {action && <div className="mt-6 flex flex-wrap justify-center gap-2">{action}</div>}
    </div>
  );
}

export function ErrorState({ message, retry }: { message: string; retry?: () => void }) {
  return (
    <div role="alert" className="border-infrared/45 bg-infrared/8 flex flex-wrap items-center gap-4 rounded-2xl border p-5">
      <CircleAlert className="text-coral size-6 shrink-0" aria-hidden />
      <p className="min-w-0 flex-1">{message}</p>
      {retry && (
        <Button look="outline" size="sm" onClick={retry}>
          Try again
        </Button>
      )}
    </div>
  );
}

/** Extra detail that stays folded until someone wants it. */
export function Disclosure({ title, hint, children, open }: { title: ReactNode; hint?: ReactNode; children: ReactNode; open?: boolean }) {
  return (
    <details className="panel group overflow-hidden" open={open}>
      <summary className="hover:bg-raised/50 flex min-h-13 list-none items-center gap-3 px-5 py-3 font-medium [&::-webkit-details-marker]:hidden">
        <span className="flex-1">{title}</span>
        {hint && <span className="text-muted text-sm font-normal">{hint}</span>}
        <svg viewBox="0 0 20 20" className="text-muted size-4 transition-transform group-open:rotate-180" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden>
          <path d="m5 8 5 5 5-5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </summary>
      <div className="border-line/70 border-t px-5 py-4">{children}</div>
    </details>
  );
}

/** Text in which `code` marks inline code. */
export function RichText({ text }: { text: string }) {
  return text.split("`").map((part, i) =>
    i % 2 ? (
      <code key={i} className="bg-raised rounded px-1.5 py-0.5 font-mono text-[0.88em] break-words">
        {part}
      </code>
    ) : (
      part
    ),
  );
}

/** Provider text stored as lines, where "## " is a heading and "- " a list item. Never rendered as HTML. */
export function StructuredText({ text }: { text: string }) {
  const blocks: ReactNode[] = [];
  let list: string[] = [];
  const flush = () => {
    if (list.length)
      blocks.push(
        <ul key={blocks.length} className="marker:text-violet my-2 list-disc space-y-1.5 pl-5">
          {list.map((item, i) => (
            <li key={i}>{item}</li>
          ))}
        </ul>,
      );
    list = [];
  };
  for (const line of text.split("\n")) {
    if (line.startsWith("- ")) {
      list.push(line.slice(2));
      continue;
    }
    flush();
    if (line.startsWith("## "))
      blocks.push(
        <h3 key={blocks.length} className="mt-5 mb-1 text-lg font-semibold first:mt-0">
          {line.slice(3)}
        </h3>,
      );
    else if (line.trim())
      blocks.push(
        <p key={blocks.length} className="my-2">
          {line}
        </p>,
      );
  }
  flush();
  return <div className="text-soft/90 max-w-[70ch] leading-relaxed break-words">{blocks}</div>;
}
