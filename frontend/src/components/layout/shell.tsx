"use client";

import clsx from "clsx";
import { Bell, Bookmark, BookOpen, Building2, ChartNoAxesColumnIncreasing, Flame, House, LogOut, Menu, Mic, Settings, ShieldCheck, Target, UserRound, FileSearch, type LucideIcon } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";
import goalArt from "../../../public/art/goal.webp";
import { Logo } from "@/components/layout/logo";
import { LinkButton, ProgressBar } from "@/components/ui/basics";
import { Dialog, ToastProvider } from "@/components/ui/overlay";
import { api } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import type { Dashboard, Me } from "@/lib/types";
import { refresh, resetData, useData } from "@/lib/use-data";

const NAV: { href: string; label: string; short: string; icon: LucideIcon; also?: string[] }[] = [
  { href: "/", label: "Home", short: "Home", icon: House },
  { href: "/match", label: "Career Match", short: "Match", icon: Target, also: ["/jobs", "/compare"] },
  { href: "/learn", label: "Learning Plan", short: "Learn", icon: BookOpen },
  { href: "/interviews", label: "Mock Interviews", short: "Interview", icon: Mic },
  { href: "/companies", label: "Company Insights", short: "Companies", icon: Building2 },
  { href: "/progress", label: "Progress", short: "Progress", icon: ChartNoAxesColumnIncreasing },
  { href: "/bookmarks", label: "Bookmarks", short: "Bookmarks", icon: Bookmark },
];

const isActive = (path: string, item: (typeof NAV)[number]) => (item.href === "/" ? path === "/" : [item.href, ...(item.also ?? [])].some((p) => path === p || path.startsWith(`${p}/`)));

function NavLinks({ path, onNavigate }: { path: string; onNavigate?: () => void }) {
  return (
    <ul className="space-y-1.5">
      {NAV.map((item) => {
        const on = isActive(path, item);
        return (
          <li key={item.href}>
            <Link
              href={item.href}
              onClick={onNavigate}
              aria-current={on ? "page" : undefined}
              className={clsx("flex min-h-12 items-center gap-3.5 rounded-2xl px-4 font-medium transition", on ? "neon neon-solar text-soft" : "text-soft/85 hover:bg-raised border-[1.5px] border-transparent")}
              style={on ? { background: "linear-gradient(100deg, #7a2a14, #6a1130) padding-box, linear-gradient(100deg, var(--color-solar), var(--color-infrared)) border-box" } : undefined}
            >
              <item.icon className={clsx("size-5", on ? "text-solar" : "text-violet")} aria-hidden />
              {item.label}
            </Link>
          </li>
        );
      })}
    </ul>
  );
}

function GoalCard({ dashboard }: { dashboard?: Dashboard }) {
  if (!dashboard?.role) return null;
  const coverage = dashboard.readiness.coverage;
  return (
    <Link href="/learn/gaps" className="neon neon-solar relative block overflow-hidden rounded-2xl p-4 pb-16">
      <Image src={goalArt} alt="" className="absolute inset-x-0 bottom-0 h-16 w-full object-cover opacity-90" />
      <span className="text-muted block text-sm">Your goal</span>
      <span className="font-display block text-lg leading-snug font-semibold">{dashboard.role.title}</span>
      {coverage !== null && (
        <span className="mt-3 flex items-center gap-3 text-sm">
          <ProgressBar value={coverage} label="Skills covered for your goal" className="flex-1" />
          <span className="font-semibold">{coverage}%</span>
        </span>
      )}
      {coverage !== null && <span className="text-muted mt-1.5 block text-xs">of needed skills covered</span>}
    </Link>
  );
}

function useDismiss(open: boolean, close: () => void) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const onPointer = (e: PointerEvent) => !box.current?.contains(e.target as Node) && close();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && close();
    document.addEventListener("pointerdown", onPointer);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("pointerdown", onPointer);
      document.removeEventListener("keydown", onKey);
    };
  }, [open, close]);
  return box;
}

const iconButton = "grid size-11 place-items-center rounded-full border border-transparent text-soft transition hover:border-line hover:bg-raised";

function Notifications() {
  const [open, setOpen] = useState(false);
  const { data } = useData<{ unread: number; items: { id: number; title: string; body: string; link: string; at: string; read: boolean }[] }>("/notifications");
  const box = useDismiss(open, () => setOpen(false));
  const toggle = async () => {
    setOpen(!open);
    if (!open && data?.unread) {
      await api("/notifications/read", { method: "POST" }).catch(() => undefined);
      setTimeout(() => void refresh("/notifications"), 1500);
    }
  };
  return (
    <div ref={box} className="relative">
      <button type="button" className={iconButton} onClick={toggle} aria-expanded={open} aria-label={data?.unread ? `Notifications, ${data.unread} unread` : "Notifications"}>
        <Bell className="size-5" aria-hidden />
        {Boolean(data?.unread) && <span className="bg-infrared absolute top-2 right-2.5 size-2.5 rounded-full" aria-hidden />}
      </button>
      {open && (
        <div className="border-line bg-raised absolute right-0 z-40 mt-2 w-[min(22rem,calc(100vw-2rem))] rounded-2xl border p-2 shadow-2xl">
          <h2 className="px-3 py-2 font-semibold">Notifications</h2>
          {data?.items.length ? (
            <ul className="max-h-96 overflow-auto">
              {data.items.map((n) => (
                <li key={n.id}>
                  <Link href={n.link || "/"} onClick={() => setOpen(false)} className={clsx("hover:bg-surface block rounded-xl px-3 py-2.5", !n.read && "bg-violet/10")}>
                    <span className="block text-[15px] font-medium">{n.title}</span>
                    <span className="text-muted block text-sm">{n.body}</span>
                    <span className="text-muted text-xs">{timeAgo(n.at)}</span>
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-muted px-3 pb-3 text-sm">
              Nothing new. Create a job alert in{" "}
              <Link className="text-solar underline" href="/bookmarks?tab=alerts" onClick={() => setOpen(false)}>
                Bookmarks
              </Link>{" "}
              to hear about new matches.
            </p>
          )}
        </div>
      )}
    </div>
  );
}

function AccountMenu({ me }: { me: Me }) {
  const [open, setOpen] = useState(false);
  const router = useRouter();
  const box = useDismiss(open, () => setOpen(false));
  const items: { href: string; label: string; icon: LucideIcon }[] = [
    { href: "/profile", label: "My technical profile", icon: UserRound },
    { href: "/resume", label: "Resume Lab", icon: FileSearch },
    { href: "/settings", label: "Settings", icon: Settings },
    ...(me.role === "admin" ? [{ href: "/admin", label: "Administration", icon: ShieldCheck }] : []),
  ];
  const signOut = async () => {
    await api("/auth/logout", { method: "POST" });
    setOpen(false);
    router.push("/");
    await resetData();
  };
  return (
    <div ref={box} className="relative">
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} aria-label="Account menu" className="from-solar via-infrared to-violet grid size-11 place-items-center rounded-full bg-linear-to-br p-[2px]">
        <span className="bg-surface font-display grid size-full place-items-center rounded-full font-semibold">{me.name.charAt(0).toUpperCase()}</span>
      </button>
      {open && (
        <div className="border-line bg-raised absolute right-0 z-40 mt-2 w-64 rounded-2xl border p-2 shadow-2xl">
          <p className="truncate px-3 pt-2 font-medium">{me.name}</p>
          <p className="text-muted truncate px-3 pb-2 text-sm">{me.email}</p>
          {items.map((item) => (
            <Link key={item.href} href={item.href} onClick={() => setOpen(false)} className="hover:bg-surface flex min-h-11 items-center gap-3 rounded-xl px-3">
              <item.icon className="text-violet size-4.5" aria-hidden /> {item.label}
            </Link>
          ))}
          <button type="button" onClick={signOut} className="hover:bg-surface flex min-h-11 w-full items-center gap-3 rounded-xl px-3 text-left">
            <LogOut className="text-violet size-4.5" aria-hidden /> Sign out
          </button>
        </div>
      )}
    </div>
  );
}

function Chrome({ children }: { children: ReactNode }) {
  const path = usePathname();
  const [menu, setMenu] = useState(false);
  const { data: me, loading } = useData<Me | null>("/auth/me");
  const { data: dashboard } = useData<Dashboard>(me?.onboarded ? "/dashboard" : null);
  const focused = /^\/interviews\/[^/]+$/.test(path); // nothing else on screen during an interview
  if (focused) return <main id="content">{children}</main>;
  return (
    <div className="mx-auto flex min-h-dvh max-w-[100rem]">
      <a href="#content" className="cta sr-only z-70 focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:px-5 focus:py-3">
        Skip to content
      </a>
      <aside className="border-line/60 sticky top-0 hidden h-dvh w-66 shrink-0 flex-col justify-between gap-6 overflow-y-auto border-r px-4 py-6 lg:flex">
        <div>
          <Link href="/" className="mb-9 block px-1" aria-label="CareerForge AI, home">
            <Logo />
          </Link>
          <nav aria-label="Main">
            <NavLinks path={path} />
          </nav>
        </div>
        <GoalCard dashboard={me ? dashboard : undefined} />
      </aside>
      <div className="min-w-0 flex-1">
        <header className="bg-void/80 sticky top-0 z-30 flex h-17 items-center justify-between gap-3 px-4 backdrop-blur-md sm:px-8 lg:static lg:bg-transparent lg:backdrop-blur-none">
          <Link href="/" className="lg:hidden" aria-label="CareerForge AI, home">
            <Logo compact />
          </Link>
          <div className="ml-auto flex items-center gap-1.5 sm:gap-2.5">
            {me && dashboard && dashboard.streak > 0 && (
              <Link href="/progress" className="border-solar/50 bg-solar/10 mr-1 hidden min-h-9 items-center gap-1.5 rounded-full border px-3.5 text-sm font-semibold sm:inline-flex">
                <Flame className="text-solar size-4" aria-hidden /> {dashboard.streak}-day streak
              </Link>
            )}
            {me ? (
              <>
                <Notifications />
                <AccountMenu me={me} />
              </>
            ) : (
              !loading && (
                <>
                  <LinkButton look="quiet" size="sm" href="/login">
                    Sign in
                  </LinkButton>
                  <LinkButton look="outline" size="sm" href="/signup">
                    Create account
                  </LinkButton>
                </>
              )
            )}
          </div>
        </header>
        <main id="content" className="animate-rise px-4 pt-3 pb-28 sm:px-8 lg:pb-14" key={path}>
          {children}
        </main>
      </div>
      <nav aria-label="Main, small screen" className="border-line bg-surface/95 fixed inset-x-0 bottom-0 z-40 grid grid-cols-5 border-t pb-[env(safe-area-inset-bottom)] backdrop-blur-md lg:hidden">
        {NAV.slice(0, 4).map((item) => {
          const on = isActive(path, item);
          return (
            <Link key={item.href} href={item.href} aria-current={on ? "page" : undefined} className={clsx("flex min-h-16 flex-col items-center justify-center gap-1 text-xs font-medium", on ? "text-solar" : "text-muted")}>
              <item.icon className="size-5.5" aria-hidden />
              {item.short}
            </Link>
          );
        })}
        <button type="button" onClick={() => setMenu(true)} className="text-muted flex min-h-16 flex-col items-center justify-center gap-1 text-xs font-medium">
          <Menu className="size-5.5" aria-hidden />
          More
        </button>
      </nav>
      <Dialog open={menu} onClose={() => setMenu(false)} title="Menu">
        <nav aria-label="All pages">
          <NavLinks path={path} onNavigate={() => setMenu(false)} />
        </nav>
      </Dialog>
    </div>
  );
}

export function Shell({ children }: { children: ReactNode }) {
  return (
    <ToastProvider>
      <Chrome>{children}</Chrome>
    </ToastProvider>
  );
}
