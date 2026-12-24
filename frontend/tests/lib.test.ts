import { describe, expect, it, vi } from "vitest";
import { safeNext } from "@/features/auth-form";
import { api, ApiError, errorText } from "@/lib/api";
import { clearDraft, keepAnswer, readAnswer, readDraft, saveDraft } from "@/lib/draft";
import { experienceText, minutesText, placeText, plural, salaryText, timeAgo } from "@/lib/format";
import { asSentence } from "@/lib/voice";

vi.mock("next/navigation", () => ({ useRouter: vi.fn(), useSearchParams: vi.fn() }));

const answer = (status: number, body: string) =>
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response(status === 204 ? null : body, { status })),
  );

describe("after signing in", () => {
  it.each(["https://evil.example", "//evil.example", "/\\evil.example", "javascript:alert(1)", "", null])("never leaves the site: %s", (value) => expect(safeNext(value)).toBe("/"));
  it("keeps a path of this site", () => expect(safeNext("/match?role=ml-engineer")).toBe("/match?role=ml-engineer"));
});

describe("requests", () => {
  it("returns data, and nothing for an empty answer", async () => {
    answer(200, '{"a":1}');
    expect(await api("/x")).toEqual({ a: 1 });
    answer(204, "");
    expect(await api("/x", { method: "DELETE" })).toBeUndefined();
  });
  it("passes on the explanation and the fields", async () => {
    answer(422, '{"detail":"Check your answers","fields":[{"field":"email","message":"Taken"}]}');
    await expect(api("/x", { body: {} })).rejects.toMatchObject({ message: "Check your answers", status: 422, fields: [{ field: "email", message: "Taken" }] });
  });
  it("explains a broken server and a lost connection in plain words", async () => {
    answer(502, "<html>Bad gateway</html>");
    await expect(api("/x")).rejects.toThrow("The server is not available right now");
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => Promise.reject(new TypeError("failed"))),
    );
    await expect(api("/x")).rejects.toThrow("We could not reach the server");
  });
  it("does not show internal errors", () => {
    expect(errorText(new TypeError("x is undefined"))).toBe("Something went wrong. Please try again.");
    expect(errorText(new ApiError("Known", 400))).toBe("Known");
  });
});

describe("answers given before signing up", () => {
  it("are kept, cleared, and ignored when damaged", () => {
    const draft = { role: "backend", experience: "fresher", skills: ["python"], country: "IN" };
    saveDraft(draft);
    expect(readDraft()).toEqual(draft);
    clearDraft();
    expect(readDraft()).toBeNull();
    sessionStorage.setItem("careerforge-draft", "{broken");
    expect(readDraft()).toBeNull();
  });
});

describe("text", () => {
  const now = Date.parse("2026-12-24T12:00:00Z");
  it.each([
    [null, "not yet"],
    ["2026-12-24T11:59:45Z", "just now"],
    ["2026-12-24T11:20:00Z", "40 minutes ago"],
    ["2026-12-24T09:00:00Z", "3 hours ago"],
    ["2026-12-23T12:00:00Z", "yesterday"],
    ["2026-10-01T12:00:00Z", "3 months ago"],
  ])("time %s", (iso, text) => expect(timeAgo(iso, now)).toBe(text));
  it("never invents experience, place or pay", () => {
    expect(experienceText({ min_years: null, max_years: null })).toBe("Experience not stated");
    expect(experienceText({ min_years: 0, max_years: null })).toBe("No experience needed");
    expect(experienceText({ min_years: 1, max_years: 3 })).toBe("1-3 years");
    expect(placeText({ places: [], location: "" })).toBe("Location not stated");
    expect(placeText({ places: ["A", "B", "C", "D"], location: "" })).toBe("A / B +2");
    expect(salaryText({ low: 1200000, high: 1800000, currency: "INR", period: "year", kind: "base" })).toBe("₹12,00,000 to ₹18,00,000 per year");
  });
  it("counts and lengths", () => {
    expect([plural(1, "job"), plural(2, "job"), plural(2, "entry", "entries")]).toEqual(["1 job", "2 jobs", "2 entries"]);
    expect([minutesText(45), minutesText(60), minutesText(95)]).toEqual(["45 min", "1 h", "1 h 35 min"]);
  });
});

describe("spoken answers", () => {
  it("become sentences", () => {
    expect(asSentence("  i use an index because  reads are faster ")).toBe("I use an index because reads are faster.");
    expect(asSentence("is that right?")).toBe("Is that right?");
    expect(asSentence("then i test it")).toBe("Then I test it.");
    expect(asSentence("   ")).toBe("");
  });
});

describe("interview drafts", () => {
  it("are kept per question and can be cleared", () => {
    keepAnswer(7, { answer: "half an answer", code: "" });
    expect(readAnswer(7)?.answer).toBe("half an answer");
    expect(readAnswer(8)).toBeNull();
    keepAnswer(7, null);
    expect(readAnswer(7)).toBeNull();
    sessionStorage.setItem("careerforge-answer-9", "{broken");
    expect(readAnswer(9)).toBeNull();
  });
});
