import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

export const PASSWORD = "violet-harbor-42";
let count = 0;

/** Makes an account with a finished profile through the API, for tests that are not about signing up. */
export async function newMember(page: Page, skills = ["python", "sql", "git"]) {
  const email = `member-${Date.now()}-${++count}@example.com`;
  const signup = await page.request.post("/api/v1/auth/signup", { data: { name: "Asha Raman", email, password: PASSWORD } });
  expect(signup.ok()).toBeTruthy();
  const start = await page.request.post("/api/v1/profile/quick-start", { data: { role: "backend", experience: "fresher", country: "IN", skills: skills.map((skill) => ({ skill, level: 2 })) } });
  expect(start.ok(), await start.text()).toBeTruthy();
  return email;
}

/** Cards rise when they are reached, so the whole page is visited first. Nothing may stay hidden afterwards. */
export async function visitWholePage(page: Page) {
  await page.evaluate(async () => {
    for (let y = 0; y < document.documentElement.scrollHeight; y += window.innerHeight * 0.7) {
      window.scrollTo({ top: y, behavior: "instant" });
      await new Promise((resolve) => setTimeout(resolve, 90));
    }
    window.scrollTo({ top: document.documentElement.scrollHeight, behavior: "instant" });
  });
  await expect(page.locator("[data-reveal]")).toHaveCount(0);
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: "instant" }));
}

export async function expectAccessible(page: Page) {
  await visitWholePage(page);
  await page.waitForTimeout(900); // words and bars are still arriving, which changes contrast
  const { violations } = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  expect(
    violations.map(
      (v) =>
        `${v.id}: ${v.nodes
          .map((n) => n.target.join(" "))
          .slice(0, 4)
          .join(" | ")}`,
    ),
  ).toEqual([]);
}

/** The page itself never scrolls sideways. */
export async function expectNoSideScroll(page: Page) {
  const extra = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(extra).toBeLessThanOrEqual(0);
}
