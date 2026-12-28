import { readFileSync } from "node:fs";
import { expect, test, type Page } from "@playwright/test";
import { newMember } from "./helpers";

/** A stand-in for the browser's speech recognition, which needs a microphone. */
async function fakeSpeech(page: Page, script: { say?: string[]; fail?: string }) {
  await page.addInitScript((plan) => {
    class Recognition {
      onresult: ((e: unknown) => void) | null = null;
      onerror: ((e: unknown) => void) | null = null;
      onend: (() => void) | null = null;
      private stopped = false;
      private said = false;
      start() {
        setTimeout(() => {
          if (plan.fail) {
            this.onerror?.({ error: plan.fail });
            return this.onend?.();
          }
          if (!this.said) plan.say?.forEach((text) => this.onresult?.({ resultIndex: 0, results: [Object.assign([{ transcript: text }], { isFinal: true })] }));
          this.said = true;
        }, 50);
      }
      stop() {
        this.stopped = true;
        this.onend?.();
      }
      abort() {
        this.stopped = true;
      }
    }
    Object.assign(window, { SpeechRecognition: Recognition, webkitSpeechRecognition: Recognition });
  }, script);
}

const startInterview = async (page: Page) => {
  await newMember(page);
  await page.goto("/interviews?mode=technical");
  await page.getByRole("button", { name: "Start interview" }).click();
  await expect(page.getByRole("timer")).toBeVisible();
};

test("an answer can be spoken, edited and survives a reload", async ({ page }) => {
  await fakeSpeech(page, { say: ["an index is a sorted structure", " it makes reads faster and writes slower"] });
  await startInterview(page);
  const answer = page.getByLabel("Your answer");
  await answer.fill("First point.");
  await page.getByRole("button", { name: "Speak your answer" }).click();
  await expect(answer).toHaveValue("First point. An index is a sorted structure. It makes reads faster and writes slower.");
  await page.getByRole("button", { name: "Stop speaking" }).click();
  await expect(page.getByRole("button", { name: "Speak your answer" })).toBeVisible();
  await page.reload();
  await expect(answer).toHaveValue(/sorted structure\. It makes reads faster/);
  await page.getByRole("button", { name: "Submit answer" }).click();
  await expect(answer).toHaveValue("");
});

test("a blocked microphone is explained and typing still works", async ({ page }) => {
  await fakeSpeech(page, { fail: "not-allowed" });
  await startInterview(page);
  await page.getByRole("button", { name: "Speak your answer" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "microphone is not allowed" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Speak your answer" })).toBeVisible();
  await page.getByLabel("Your answer").fill("Typed instead.");
});

test("search finds pages, topics and companies from the keyboard", async ({ page }) => {
  await newMember(page);
  await page.goto("/");
  await expect(page.getByText("Continue your career journey")).toBeVisible();
  await page.keyboard.press("Control+k");
  await page.keyboard.type("docker");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/learn\/docker/);
  await expect(page.getByRole("heading", { level: 1, name: "Docker" })).toBeVisible();
});

test("animations can be switched off, and that is remembered", async ({ page }) => {
  await newMember(page);
  await page.goto("/progress");
  await page.getByRole("button", { name: /account/i }).click();
  await page.getByRole("switch", { name: "Animations" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-motion", "calm");
  await page.goto("/match");
  await expect(page.locator("html")).toHaveAttribute("data-motion", "calm");
  await expect(page.locator("[data-reveal]")).toHaveCount(0);
  const moving = await page.evaluate(() => document.getAnimations().filter((a) => a.playState === "running" && Number(a.effect?.getComputedTiming().duration) > 50).length);
  expect(moving).toBe(0);
});

test("the device setting for less motion is respected", async ({ browser }) => {
  const context = await browser.newContext({ reducedMotion: "reduce" });
  const page = await context.newPage();
  await page.goto("http://127.0.0.1:3000/");
  await expect(page.locator("html")).toHaveAttribute("data-motion", "calm");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Dream Job");
  await context.close();
});

test("the study plan can be added to a calendar", async ({ page }) => {
  await newMember(page);
  await page.request.post("/api/v1/curriculum", { data: {} });
  await page.goto("/learn/planner");
  const [download] = await Promise.all([page.waitForEvent("download"), page.getByRole("link", { name: "Add to my calendar" }).click()]);
  expect(download.suggestedFilename()).toBe("careerforge-study-plan.ics");
  expect(readFileSync(await download.path(), "utf8")).toContain("BEGIN:VEVENT");
});

test("skills on the progress map open their lesson", async ({ page }) => {
  await newMember(page);
  await page.goto("/progress");
  const python = page.getByRole("link", { name: /^Python, / });
  await python.focus();
  await expect(page.getByText(/Intermediate, your own rating/i)).toBeVisible();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/learn\/python/);
});

test("the job page shows how to raise the score, and the market counts skills", async ({ page }) => {
  await newMember(page);
  const matches = (await (await page.request.get("/api/v1/matches?everywhere=true&all_roles=true")).json()) as { items: { job: { id: string }; match: { missing: string[] } }[] };
  const job = matches.items.find((i) => i.match.missing.length)!.job.id;
  await page.goto(`/jobs/${job}`);
  await expect(page.getByRole("heading", { name: "How to raise this score" })).toBeVisible();
  await expect(page.getByText(/^\d+ to \d+/).first()).toBeVisible();
  await page.goto("/market?role=backend&country=all");
  await expect(page.getByRole("heading", { name: "Skills these jobs name" })).toBeVisible();
  await page.getByLabel("Role").selectOption("mobile");
  await expect(page).toHaveURL(/role=mobile/);
});

test("wrong answers come back as cards", async ({ page }) => {
  await newMember(page);
  const check = (await (await page.request.get("/api/v1/assessments/git")).json()) as { seed: string; questions: { id: number }[] };
  const answers = Object.fromEntries(check.questions.map((q) => [q.id, "nothing"]));
  expect((await page.request.post("/api/v1/assessments/git", { data: { seed: check.seed, answers } })).ok()).toBeTruthy();
  await page.goto("/learn/mistakes");
  await expect(page.getByText("6 questions left")).toBeVisible();
  await page.getByRole("button", { name: "Show the answer" }).click();
  await page.getByRole("button", { name: "I know it now" }).click();
  await expect(page.getByText("5 questions left")).toBeVisible();
  await page.getByRole("button", { name: "Show the answer" }).click();
  await page.getByRole("button", { name: "Show it again later" }).click();
  await expect(page.getByText("5 questions left")).toBeVisible();
});
