import { expect, test } from "@playwright/test";
import { expectAccessible, expectNoSideScroll, newMember } from "./helpers";

const PUBLIC = ["/", "/login", "/signup", "/companies", "/companies/razorpay", "/market?role=backend&country=all"];
const PRIVATE = ["/", "/match", "/learn", "/learn/planner", "/learn/gaps", "/learn/mistakes", "/learn/sql", "/learn/sql/check", "/market", "/interviews", "/progress", "/bookmarks", "/bookmarks?tab=applications", "/bookmarks?tab=alerts", "/profile", "/resume", "/settings"];

for (const path of PUBLIC)
  test(`visitor page ${path} fits the screen and is accessible`, async ({ page }) => {
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    await expectNoSideScroll(page);
    await expectAccessible(page);
  });

test("member pages fit the screen and are accessible", async ({ page }) => {
  test.setTimeout(180_000);
  await newMember(page);
  const jobs = (await (await page.request.get("/api/v1/jobs?limit=3")).json()) as { items: { id: string }[] };
  const ids = jobs.items.map((j) => j.id);
  await page.request.put(`/api/v1/saved/${ids[0]}`, { data: { is_target: true } });
  await page.request.post("/api/v1/applications", { data: { job_id: ids[0], status: "applied" } });
  expect((await page.request.post("/api/v1/curriculum", { data: {} })).ok()).toBeTruthy();
  const session = (await (await page.request.post("/api/v1/interviews", { data: { mode: "technical", difficulty: 1, duration: 20 } })).json()) as { id: string; current: string };
  for (const path of [...PRIVATE, `/jobs/${ids[0]}`, `/compare?jobs=${ids.join(",")}`, `/interviews/${session.id}`])
    await test.step(path, async () => {
      await page.goto(path);
      await page.waitForLoadState("networkidle");
      await expect(page.locator("h1, h2").first()).toBeVisible();
      await expectNoSideScroll(page);
      await expectAccessible(page);
    });
  await page.request.post(`/api/v1/interviews/${session.id}/answers`, { data: { question_id: session.current, answer: "It keeps rows sorted so that lookups are fast, at the cost of slower writes.", skipped: false, seconds: 30 } });
  await page.request.post(`/api/v1/interviews/${session.id}/finish`);
  await page.goto(`/interviews/${session.id}/report`);
  await expect(page.getByRole("heading", { name: "Practice score" })).toBeVisible();
  await expectNoSideScroll(page);
  await expectAccessible(page);
});

test("the main path works with the keyboard", async ({ page }) => {
  await page.goto("/");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: /skip/i })).toBeFocused();
  await page.getByLabel("Your tech stack").focus();
  await page.keyboard.type("Docker");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "Remove Docker" })).toBeVisible();
});
