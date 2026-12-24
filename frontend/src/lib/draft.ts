export interface Draft {
  role: string;
  experience: string;
  skills: string[];
  country: string;
}

const KEY = "careerforge-draft";

/** Answers given before signing up, kept only in this browser tab. */
export function saveDraft(draft: Draft) {
  try {
    sessionStorage.setItem(KEY, JSON.stringify(draft));
  } catch {
    // Storage can be blocked. The person is asked again after signing up.
  }
}

export function readDraft(): Draft | null {
  try {
    const value: unknown = JSON.parse(sessionStorage.getItem(KEY) ?? "null");
    return value && typeof value === "object" && "role" in value ? (value as Draft) : null;
  } catch {
    return null;
  }
}

export function clearDraft() {
  try {
    sessionStorage.removeItem(KEY);
  } catch {
    // Nothing to clear.
  }
}

const answerKey = (question: number) => `careerforge-answer-${question}`;

/** An interview answer in progress, kept in this tab so a reload does not lose it. */
export function readAnswer(question: number): { answer: string; code: string } | null {
  try {
    const value: unknown = JSON.parse(sessionStorage.getItem(answerKey(question)) ?? "null");
    return value && typeof value === "object" && "answer" in value ? (value as { answer: string; code: string }) : null;
  } catch {
    return null;
  }
}

export function keepAnswer(question: number, value: { answer: string; code: string } | null) {
  try {
    if (value) sessionStorage.setItem(answerKey(question), JSON.stringify(value));
    else sessionStorage.removeItem(answerKey(question));
  } catch {
    // Storage can be blocked. The answer then lives only on the page.
  }
}

const ZONES: Record<string, string> = {
  "Asia/Kolkata": "IN",
  "Asia/Calcutta": "IN",
  "Asia/Singapore": "SG",
  "Asia/Dubai": "AE",
  "Asia/Tokyo": "JP",
  "Asia/Dhaka": "BD",
  "Asia/Colombo": "LK",
  "Asia/Karachi": "PK",
  "Asia/Kathmandu": "NP",
  "Europe/London": "GB",
  "Europe/Dublin": "IE",
  "Europe/Berlin": "DE",
  "Europe/Paris": "FR",
  "Europe/Amsterdam": "NL",
  "Europe/Madrid": "ES",
  "Europe/Lisbon": "PT",
  "Europe/Warsaw": "PL",
  "America/New_York": "US",
  "America/Chicago": "US",
  "America/Denver": "US",
  "America/Los_Angeles": "US",
  "America/Toronto": "CA",
  "America/Vancouver": "CA",
  "America/Sao_Paulo": "BR",
  "Australia/Sydney": "AU",
  "Australia/Melbourne": "AU",
};

/** A first guess for the country field, from the device's time zone. The person can change it. */
export function guessCountry(): string {
  return ZONES[Intl.DateTimeFormat().resolvedOptions().timeZone] ?? "";
}
