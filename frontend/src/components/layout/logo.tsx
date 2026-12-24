import { useId } from "react";

/** The ringed-planet mark from the approved design, drawn as a vector. */
export function LogoMark({ className = "size-10" }: { className?: string }) {
  const id = useId();
  return (
    <svg viewBox="0 0 48 48" className={className} aria-hidden>
      <defs>
        <linearGradient id={id} x1="0" y1="1" x2="1" y2="0">
          <stop offset="0" stopColor="#FF315A" />
          <stop offset="0.45" stopColor="#FF6A1A" />
          <stop offset="1" stopColor="#FFC928" />
        </linearGradient>
      </defs>
      <g fill="none" stroke={`url(#${id})`} strokeLinecap="round" transform="rotate(-38 24 24)">
        <path d="M13.2 21.5a11.2 11.2 0 0 1 21.4-1.2" strokeWidth="4.2" />
        <path d="M34.8 26.4a11.2 11.2 0 0 1-21.2 1.6" strokeWidth="4.2" />
        <path d="M9.5 18.6C3.6 21 .9 24 2.3 26.4c2.5 4.3 14.7 4 27.2.6S50 17.6 47.5 13.5c-1.3-2.2-5.6-2.8-11.2-2" strokeWidth="2.7" transform="translate(-1 4)" />
      </g>
    </svg>
  );
}

export function Logo({ compact }: { compact?: boolean }) {
  return (
    <span className="flex items-center gap-2.5">
      <LogoMark className={compact ? "size-8" : "size-10"} />
      <span className={`font-display font-semibold tracking-tight ${compact ? "text-lg" : "text-[22px]"}`}>
        CareerForge <span className="from-coral to-violet bg-linear-to-r bg-clip-text text-transparent">AI</span>
      </span>
    </span>
  );
}
