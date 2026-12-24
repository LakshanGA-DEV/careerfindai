import type { JobCard } from "@/lib/types";

const relative = new Intl.RelativeTimeFormat("en", { numeric: "auto" });

export function timeAgo(iso: string | null | undefined, now = Date.now()): string {
  if (!iso) return "not yet";
  const minutes = Math.round((new Date(iso).getTime() - now) / 60000);
  if (Math.abs(minutes) < 1) return "just now";
  if (Math.abs(minutes) < 60) return relative.format(minutes, "minute");
  if (Math.abs(minutes) < 60 * 24) return relative.format(Math.round(minutes / 60), "hour");
  if (Math.abs(minutes) < 60 * 24 * 45) return relative.format(Math.round(minutes / 1440), "day");
  return relative.format(Math.round(minutes / 43200), "month");
}

export function shortDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en", { day: "numeric", month: "short", year: "numeric" });
}

export function salaryText(salary: NonNullable<JobCard["salary"]>): string {
  const format = new Intl.NumberFormat(salary.currency === "INR" ? "en-IN" : "en", { style: "currency", currency: salary.currency, maximumFractionDigits: 0 });
  const range = salary.low === salary.high ? format.format(salary.low) : `${format.format(salary.low)} to ${format.format(salary.high)}`;
  return `${range} per ${salary.period}`;
}

const SALARY_KIND: Record<string, string> = {
  base: "Base salary, stated in the listing",
  total: "Total pay, stated in the listing",
  stated: "Pay stated in the listing",
  estimated: "Estimate by the job source, not by the employer",
};
export const salaryKind = (kind: string) => SALARY_KIND[kind] ?? "Pay from the job source";

export function experienceText(job: Pick<JobCard, "min_years" | "max_years">): string {
  if (job.min_years === null) return "Experience not stated";
  if (job.max_years) return `${job.min_years}-${job.max_years} years`;
  return job.min_years === 0 ? "No experience needed" : `${job.min_years}+ years`;
}

export function placeText(job: Pick<JobCard, "places" | "location">): string {
  if (!job.places.length) return job.location || "Location not stated";
  return job.places.length > 2 ? `${job.places.slice(0, 2).join(" / ")} +${job.places.length - 2}` : job.places.join(" / ");
}

export function minutesText(minutes: number): string {
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.floor(minutes / 60);
  return minutes % 60 ? `${hours} h ${minutes % 60} min` : `${hours} h`;
}

export const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);
export const plural = (count: number, word: string, many = `${word}s`) => `${count} ${count === 1 ? word : many}`;
