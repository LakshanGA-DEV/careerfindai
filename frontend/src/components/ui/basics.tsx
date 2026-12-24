import clsx from "clsx";
import { CircleAlert, Inbox, LoaderCircle, type LucideIcon } from "lucide-react";
import Link from "next/link";
import type { ButtonHTMLAttributes, ComponentProps, HTMLAttributes, ReactNode } from "react";

type Look = "cta" | "outline" | "quiet" | "danger";
type Size = "sm" | "md" | "lg";

const LOOKS: Record<Look, string> = {
  cta: "cta",
  outline: "inline-flex items-center justify-center gap-2 rounded-full border border-violet/50 bg-violet/10 font-medium text-soft transition hover:border-violet hover:bg-violet/20",
  quiet: "inline-flex items-center justify-center gap-2 rounded-full font-medium text-muted transition hover:bg-raised hover:text-soft",
  danger: "inline-flex items-center justify-center gap-2 rounded-full border border-infrared/60 bg-infrared/10 font-medium text-soft transition hover:bg-infrared/25",
};
const SIZES: Record<Size, string> = { sm: "min-h-9 px-3.5 text-sm", md: "min-h-11 px-5 text-[15px]", lg: "min-h-13 px-7 text-base" };

export function buttonClass(look: Look = "cta", size: Size = "md", className?: string) {
  return clsx(LOOKS[look], SIZES[size], "disabled:cursor-not-allowed disabled:opacity-55", className);
}

export function Button({ look = "cta", size = "md", busy, className, children, disabled, ...rest }: ButtonHTMLAttributes<HTMLButtonElement> & { look?: Look; size?: Size; busy?: boolean }) {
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

export function PageHeader({ title, lead, action }: { title: string; lead?: ReactNode; action?: ReactNode }) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-x-6 gap-y-4">
      <div className="min-w-0">
        <h1 className="text-3xl font-semibold sm:text-4xl">{title}</h1>
        {lead && <div className="text-muted mt-2 max-w-2xl">{lead}</div>}
      </div>
      {action && <div className="flex flex-wrap gap-2">{action}</div>}
    </header>
  );
}

export function ProgressBar({ value, label, className }: { value: number; label: string; className?: string }) {
  const safe = Math.max(0, Math.min(100, value));
  return (
    <div role="progressbar" aria-label={label} aria-valuenow={safe} aria-valuemin={0} aria-valuemax={100} className={clsx("bg-line/70 h-2.5 overflow-hidden rounded-full", className)}>
      <div className="from-solar via-molten to-infrared h-full rounded-full bg-linear-to-r transition-[width] duration-700" style={{ width: `${safe}%` }} />
    </div>
  );
}

export function Ring({ value, size = 64, label }: { value: number; size?: number; label: string }) {
  const radius = 26;
  const length = 2 * Math.PI * radius;
  const color = value >= 70 ? "var(--color-solar)" : value >= 50 ? "var(--color-molten)" : "var(--color-coral)";
  return (
    <div className="relative shrink-0" style={{ width: size, height: size }} role="img" aria-label={`${label}: ${value} out of 100`}>
      <svg viewBox="0 0 64 64" className="-rotate-90" aria-hidden>
        <circle cx="32" cy="32" r={radius} fill="none" stroke="var(--color-line)" strokeWidth="5.5" />
        <circle cx="32" cy="32" r={radius} fill="none" stroke={color} strokeWidth="5.5" strokeLinecap="round" strokeDasharray={length} strokeDashoffset={length * (1 - value / 100)} className="transition-[stroke-dashoffset] duration-700" />
      </svg>
      <span className="font-display absolute inset-0 grid place-items-center font-semibold" style={{ fontSize: size * 0.3 }} aria-hidden>
        {value}
      </span>
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={clsx("bg-raised animate-pulse-soft rounded-2xl", className)} aria-hidden />;
}

export function Loading({ rows = 3, label = "Loading" }: { rows?: number; label?: string }) {
  return (
    <div role="status" className="space-y-3">
      <span className="sr-only">{label}</span>
      {Array.from({ length: rows }, (_, i) => (
        <Skeleton key={i} className="h-24" />
      ))}
    </div>
  );
}

export function EmptyState({ icon: Icon = Inbox, title, children, action }: { icon?: LucideIcon; title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="panel flex flex-col items-center px-6 py-12 text-center">
      <Icon className="text-violet mb-4 size-9" aria-hidden />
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
    else if (line.trim()) blocks.push(<p key={blocks.length} className="my-2">{line}</p>);
  }
  flush();
  return <div className="text-soft/90 max-w-[70ch] leading-relaxed break-words">{blocks}</div>;
}
