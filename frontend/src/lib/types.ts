export type Readiness = "reach" | "target" | "accessible";
export type Freshness = "live" | "cached" | "expired" | "demo";

export interface Me {
  id: string;
  name: string;
  email: string;
  role: "user" | "admin";
  onboarded: boolean;
}

export interface Catalog {
  roles: { key: string; title: string; core: string[] }[];
  skills: { key: string; name: string; category: string; aliases: string[] }[];
  levels: { value: number; name: string }[];
  experience: { key: string; name: string; years: number }[];
  countries: { code: string; name: string }[];
  cities: { name: string; country: string }[];
  company_categories: { key: string; name: string }[];
  practice: { checks: number; interviews: number };
}

export interface JobCard {
  id: string;
  title: string;
  role: string;
  role_title: string;
  seniority: string;
  company: { slug: string; name: string; categories: string[] };
  location: string;
  places: string[];
  arrangement: string;
  employment_type: string;
  min_years: number | null;
  max_years: number | null;
  salary: { low: number; high: number; currency: string; period: string; kind: string } | null;
  published_at: string | null;
  freshness: Freshness;
  source: { provider: string; kind: string; attribution: string; url: string; first_seen_at: string; retrieved_at: string; verified_at: string };
  skills: string[];
}

export interface JobDetail extends JobCard {
  description: string;
  description_is_partial: boolean;
  apply_url: string;
  deadline_at: string | null;
  expired_at: string | null;
  sponsorship: string | null;
  authorisation_note: string;
  requirements: { skill: string; name: string; kind: "required" | "preferred"; group: number | null; evidence: string }[];
}

export interface MatchBrief {
  score: number;
  readiness: Readiness;
  readiness_reason: string;
  eligibility: "eligible" | "check" | "blocked";
  confidence: "low" | "medium" | "high";
  coverage: number | null;
  matched: string[];
  missing: string[];
}

export interface MatchedJob {
  job: JobCard;
  match: MatchBrief;
  saved: boolean;
  application: string | null;
}

export interface MatchPage {
  items: MatchedJob[];
  total: number;
  page: number;
  pages: number;
  counts: Record<Readiness, number>;
  region_applied: boolean;
}

export interface JobPage {
  items: JobCard[];
  total: number;
  page: number;
  pages: number;
}

export interface SkillVerdict {
  skill: string;
  name: string;
  status: "met" | "improve" | "related" | "missing";
  level: number;
  verified: boolean;
  evidence: boolean;
  inferred_from: string;
}

export interface GapRow {
  skill: string;
  name: string;
  level_name: string;
  needed_name: string;
  verified: boolean;
  required_count: number;
  preferred_count: number;
  job_count: number;
  why: string;
  head_start: string;
  from_baseline: boolean;
  jobs: { id: string; title: string; company: string }[];
}

export interface Effort {
  tasks: { kind: string; task: string; skill: string; low: number; high: number }[];
  low: number;
  high: number;
  hours_per_week: number;
  weeks_low: number | null;
  weeks_high: number | null;
  assumptions: string[];
}

export interface GapReport {
  basis: "selected" | "closest" | "job";
  jobs: { id: string; title: string; company: string }[];
  covered: GapRow[];
  improve: GapRow[];
  missing: GapRow[];
  optional: GapRow[];
  fundamentals: GapRow[];
  coverage: number | null;
  prerequisites: { skill: string; name: string; needed_for: string }[];
  practical: { skill: string; name: string }[];
}

export interface ProjectIdea {
  key: string;
  title: string;
  objective: string;
  outcomes: string[];
  features: string[];
  architecture: string;
  level: string;
  hours: [number, number];
  proof: string[];
  stack: string[];
  closes: string[];
  proves: string[];
}

export interface FullGapReport extends GapReport {
  effort: Effort;
  transferable: { name: string; note: string }[];
  projects: ProjectIdea[];
}

export interface Boosts {
  skills: { skill: string; name: string; required: boolean; known: boolean; level: string; score: number; gain: number; readiness: Readiness; hours_low: number; hours_high: number }[];
  together: { skills: string[]; score: number; readiness: Readiness } | null;
}

export interface SkillImpact {
  considered: number;
  local: boolean;
  skills: {
    skill: string;
    name: string;
    jobs: number;
    moved: number;
    average_gain: number;
    hours_low: number;
    hours_high: number;
    examples: { id: string; title: string; company: string; score: number; after: number; readiness: Readiness }[];
  }[];
}

export interface Market {
  role: string;
  role_title: string;
  country: string;
  personal: boolean;
  total: number;
  readable: number;
  companies: number;
  skills: { skill: string; name: string; count: number; required: number; share: number; level: number }[];
  experience: { name: string; count: number }[];
  levels: { name: string; count: number }[];
  arrangements: { name: string; count: number }[];
  cities: { name: string; count: number }[];
  employers: { slug: string; name: string; count: number }[];
  pay: { currency: string; count: number; low: number; high: number }[];
  pay_stated: number;
}

export interface Mistake {
  skill: string;
  name: string;
  id: number;
  question: string;
  chosen: string;
  answer: string;
  explanation: string;
  at: string;
}

export interface MatchDetail {
  boosts: Boosts;
  match: MatchBrief & {
    checks: { check: string; status: "pass" | "check" | "fail"; detail: string }[];
    dimensions: { key: string; score: number | null; weight: number; effective_weight: number }[];
    skills: { needed_level: string; coverage: number | null; required: SkillVerdict[]; preferred: SkillVerdict[] };
    experience: { summary: string; candidate_years: number; required_years: number | null; score: number };
    role_note: string;
    evidence_note: string;
    preference_notes: string[];
  };
  gaps: GapReport;
  effort: Effort;
  saved: boolean;
  is_target: boolean;
  application: { id: string; status: string } | null;
}

export interface PlanLesson {
  key: string;
  kind: "learn" | "practise" | "build" | "check" | "revise";
  title: string;
  minutes: number;
  done?: boolean;
}

export interface PlanModule {
  skill: string;
  name: string;
  phase: number;
  track: "core" | "company";
  why: string;
  companies: string[];
  hours_low: number;
  hours_high: number;
  status: "mastered" | "completed" | "needs_revision" | "in_progress" | "not_started";
  has_check: boolean;
  has_lesson: boolean;
  last_score: number | null;
  lessons: PlanLesson[];
}

export interface Plan {
  id: string;
  version: number;
  role: string;
  reason: string;
  basis: { kind: string; jobs: { id: string; title: string; company: string }[] };
  created_at: string;
  progress: number;
  lessons_done: number;
  lessons_total: number;
  hours_low: number;
  hours_high: number;
  current: { skill: string; name: string; phase: number; why: string; lesson: PlanLesson | null } | null;
  phases: { number: number; name: string; status: "done" | "current" | "upcoming"; modules: PlanModule[] }[];
}

export interface LessonPage {
  skill: string;
  name: string;
  level: string;
  intro: string;
  objectives: string[];
  exercise: string;
  project: string;
  written: boolean;
  prerequisites: { skill: string; name: string }[];
  resources: { title: string; url: string; publisher: string; kind: string; checked_at: string | null; verified: boolean }[];
  lessons: PlanLesson[];
  why: string;
  in_plan: boolean;
  needs_revision: boolean;
  progress: Record<string, { done: boolean; notes: string; link: string }>;
  has_check: boolean;
  pass_score: number;
  attempts: { id: string; score: number; at: string; level: string }[];
  mastery: string;
  helper_available: boolean;
}

export interface Dashboard {
  name: string;
  role: { key: string; title: string } | null;
  completeness: { percent: number; missing: { name: string; link: string }[] };
  streak: number;
  next_action: { kind: string; title: string; detail: string; button: string; link: string };
  readiness: { coverage: number | null; basis: string; jobs: number; covered: number; to_learn: number; top_gaps: { skill: string; name: string; why: string }[] };
  match_counts: Record<Readiness, number>;
  picks: { job: JobCard; match: MatchBrief }[];
  plan: Pick<Plan, "progress" | "current" | "lessons_done" | "lessons_total"> | null;
  today: { id: string; title: string; minutes: number; status: string; skill: string; kind: string }[];
  interviews: { id: string; mode: string; score: number; at: string }[];
  saved: number;
  checks: number;
  applications: number;
}

export interface CompanyCard {
  slug: string;
  name: string;
  industry: string;
  description: string;
  headquarters: string;
  categories: { key: string; name: string }[];
  website: string;
  careers_url: string;
  tech_areas: string[];
  roles: { key: string; title: string }[];
  open_jobs: number;
  has_feed: boolean;
  fit: { score: number; readiness: Readiness } | null;
  saved: boolean;
  origin: string;
  is_demo: boolean;
  source_url: string;
  verified_at: string | null;
}

export interface CompanyDetail extends CompanyCard {
  jobs: { job: JobCard; score: number | null; readiness: Readiness | null }[];
  technology: { skill: string; name: string; required: number; preferred: number }[];
  hiring_process: {
    verified: { stage: string; title: string; summary: string; applies_to: string; source_url: string; verified_at: string }[];
    common_practice: { stage: string; title: string; summary: string }[];
  };
  source: { provider: string; last_success_at: string | null; last_error: boolean } | null;
}

export interface InterviewHeader {
  id: string;
  mode: "technical" | "coding" | "project" | "behavioural";
  mode_name: string;
  stage: string;
  role: string;
  company: { slug: string; name: string } | null;
  job: { id: string; title: string } | null;
  difficulty: number;
  duration: number;
  status: "active" | "completed" | "abandoned";
  started_at: string;
  finished_at: string | null;
  score: number | null;
}

export interface CodeProblem {
  statement: string;
  constraints: string[];
  function: string;
  starter: string;
  examples: { input: unknown[]; output: unknown }[];
  tests: { input: unknown[]; output: unknown }[];
}

export interface InterviewQuestion {
  id: number;
  prompt: string;
  skill: string;
  is_follow_up: boolean;
  answered: boolean;
  problem: CodeProblem | null;
  origin: string;
  answer: string;
}

export interface InterviewView extends InterviewHeader {
  seconds_left: number;
  questions: InterviewQuestion[];
  current: number | null;
}

export interface InterviewReport extends InterviewHeader {
  report: {
    overall: number;
    dimensions: { key: string; name: string; score: number }[];
    skills: { skill: string; name: string; score: number }[];
    revise: { skill: string; name: string; score: number }[];
    strengths: string[];
    improve: string[];
    answered: number;
    skipped: number;
    not_reached: number;
  };
  questions: (InterviewQuestion & {
    code: string;
    tests: { passed: number; total: number } | null;
    skipped: boolean;
    score: number;
    dimensions: { key: string; name: string; score: number }[];
    feedback: { strengths: string[]; missing: string[]; incorrect: string[]; improvements: string[]; example_answer: string; points_covered: number; points_total: number };
    reviewed_by: string;
  })[];
  limits: string[];
  previous: { score: number; at: string } | null;
}

export interface Profile {
  name: string;
  roles: { key: string; title: string }[];
  experience: string;
  years_total: number;
  years_relevant: number;
  counted_years: number;
  current_field: string;
  github_url: string;
  portfolio_url: string;
  linkedin_url: string;
  skills: {
    skill: string;
    name: string;
    category: string;
    claimed: number;
    claimed_name: string;
    assessed: number | null;
    assessed_name: string | null;
    in_project: boolean;
    evidence: { id: number; kind: string; detail: string; reference: string }[];
  }[];
  projects: { id: string; title: string; description: string; url: string; kind: string; skills: string[] }[];
  experiences: { id: string; kind: string; title: string; organisation: string; months: number; relevant: boolean; production: boolean }[];
  preferences: {
    country: string;
    cities: string[];
    work_countries: string[];
    arrangements: string[];
    salary_min: number | null;
    salary_currency: string;
    minutes_per_day: number;
    study_days: number[];
    preferred_time: string;
    revision_day: number | null;
    target_date: string | null;
    blocked_dates: string[];
  };
  completeness: { percent: number; missing: { name: string; link: string }[] };
  resume_consent: boolean;
  github_consent: boolean;
}

export interface DocumentRecord {
  id: string;
  filename: string;
  size: number;
  uploaded_at: string;
  confirmed: boolean;
  extraction: {
    skills: { skill: string; name: string; confidence: number; context: string; used_in_work: boolean }[];
    projects: { title: string; description: string; skills: string[] }[];
    certifications: string[];
    periods: { kind: string; text: string; title?: string; organisation?: string; months?: number | null }[];
  };
}

export interface DataStatus {
  open_jobs: number;
  last_success_at: string | null;
  sources: number;
  failing: number;
  waiting: number;
  mode: "live" | "demo" | "empty";
  providers: string[];
  message: string;
}
