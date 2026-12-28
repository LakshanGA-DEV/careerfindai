import { expect, test } from "@playwright/test";
import { newMember, PASSWORD } from "./helpers";

test("a new visitor goes from skills to a job, a plan and a practice interview", async ({ page }) => {
  test.setTimeout(150_000);
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Dream Job");

  await test.step("missing answers are explained next to the field", async () => {
    await page.getByRole("button", { name: "Find My Path" }).click();
    await expect(page.getByText("Choose the role you want")).toBeVisible();
  });

  await test.step("three answers, then an account", async () => {
    await page.getByLabel("Target role").selectOption("backend");
    await page.getByLabel("Experience").selectOption({ label: "Fresher" });
    const stack = page.getByLabel("Your tech stack");
    for (const skill of ["Python", "SQL"]) {
      await stack.fill(skill);
      await page.getByRole("option", { name: skill }).first().click();
    }
    await page.getByRole("button", { name: "Find My Path" }).click();
    await expect(page).toHaveURL(/signup/);
    await page.getByLabel("Name").fill("Asha Raman");
    await page.getByLabel("Email").fill(`journey-${Date.now()}@example.com`);
    await page.getByLabel("Password").fill(PASSWORD);
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page).toHaveURL(/match/);
  });

  await test.step("jobs are grouped and labelled honestly", async () => {
    for (const group of ["Reach", "Target", "Accessible"]) await expect(page.getByRole("heading", { name: group })).toBeVisible();
    await expect(page.getByText("These are demonstration listings, not real vacancies.")).toBeVisible();
    await page.locator('main a[href^="/jobs/"]').first().click();
  });

  await test.step("the source and check time of a job are visible", async () => {
    await expect(page.getByRole("heading", { name: "How you match" })).toBeVisible();
    await expect(page.getByText("Last checked")).toBeVisible();
    await expect(page.getByText("Retrieved", { exact: true })).toBeVisible();
    await expect(page.getByRole("link", { name: "Original listing" })).toHaveAttribute("href", /^https:\/\//);
    await page.getByRole("button", { name: "Save job" }).click();
    await expect(page.getByRole("button", { name: /saved/i }).first()).toBeVisible();
    await page.getByRole("button", { name: "I applied" }).click();
    await expect(page.getByRole("link", { name: /applied|application/i }).first()).toBeVisible();
  });

  await test.step("the plan is built from the saved job", async () => {
    await page.getByRole("navigation", { name: "Main", exact: true }).getByRole("link", { name: "Learning Plan" }).click();
    await page.getByRole("button", { name: "Create my plan" }).click();
    await expect(page.getByRole("heading", { name: "Your personalised curriculum" })).toBeVisible();
    await page.getByRole("link", { name: "Weekly planner" }).click();
    await expect(page.getByRole("button", { name: "Next week" })).toBeVisible();
    await page.getByRole("link", { name: "Skill gaps" }).click();
    await expect(page.getByRole("heading", { name: "Your skill gaps" })).toBeVisible();
  });

  await test.step("a technical interview ends in a report", async () => {
    await page.getByRole("navigation", { name: "Main", exact: true }).getByRole("link", { name: "Mock Interviews" }).click();
    await page.getByRole("button", { name: "Start interview" }).click();
    await expect(page.getByRole("timer")).toBeVisible();
    await expect(page.getByRole("navigation", { name: "Main", exact: true })).toHaveCount(0);
    await page.getByRole("button", { name: "Submit answer" }).click();
    await expect(page.getByText("Write an answer first, or skip this question.")).toBeVisible();
    await page
      .getByLabel("Your answer")
      .fill("An index is a sorted structure, usually a B-tree, that lets the database find rows without reading the whole table. It speeds up reads but every write must also update it, so I would add one for columns used in filters and check the query plan.");
    await page.getByRole("button", { name: "Submit answer" }).click();
    await expect(page.getByLabel("Your answer")).toHaveValue("");
    await page.reload(); // answers survive a refresh
    await expect(page.getByText(/^2 of \d+$/)).toBeVisible();
    const done = page.getByRole("heading", { name: "That was the last question" });
    for (let i = 0; i < 20 && !(await done.isVisible()); i++) {
      await page.getByRole("button", { name: "Skip question" }).click();
      await page.waitForTimeout(250);
    }
    await page.getByRole("button", { name: "See my report" }).click();
    await expect(page.getByRole("heading", { name: "Practice score" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Question by question" })).toBeVisible();
  });

  await test.step("progress shows the practice", async () => {
    await page.goto("/progress");
    await expect(page.getByRole("heading", { name: "Interview practice" })).toBeVisible();
  });
});

test("code runs in the browser, is tested, and a loop is stopped", async ({ page }) => {
  test.setTimeout(150_000);
  await newMember(page);
  await page.goto("/interviews?mode=coding");
  await page.getByRole("button", { name: "Start interview" }).click();
  const editor = page.getByLabel("Your Python code");
  const starter = await editor.inputValue();
  const name = /def (\w+)\(/.exec(starter)?.[1] ?? "";
  const run = page.getByRole("button", { name: "Run tests" });
  await run.click();
  await expect(page.getByText(/\d+ of \d+ tests passed/)).toBeVisible({ timeout: 60_000 });
  await editor.fill(`def ${name}(*args):\n    import js\n    return js.fetch("/api/v1/profile")`);
  await run.click();
  await expect(page.getByText(/^0 of \d+ tests passed/)).toBeVisible({ timeout: 60_000 });
  await editor.fill(`def ${name}(*args):\n    while True:\n        pass`);
  await run.click();
  await expect(page.getByText(/Stopped after 8 seconds/)).toBeVisible({ timeout: 60_000 });
  await page.getByRole("button", { name: "End" }).click();
  await expect(page.getByRole("dialog")).toContainText("there will be no report");
});

test("a knowledge check changes the level on record", async ({ page }) => {
  await newMember(page);
  await page.goto("/learn/sql/check");
  await expect(page.getByRole("heading", { name: "SQL check" })).toBeVisible();
  for (let i = 0; i < 20; i++) {
    await expect(page.getByText(`${i + 1} of 6`)).toBeVisible();
    await expect(page.locator("fieldset")).toHaveCount(1); // the last question has slid away
    await page.getByRole("radio").first().check();
    const finish = page.getByRole("button", { name: /see|finish|result/i });
    if (await finish.isVisible()) {
      await finish.click();
      break;
    }
    await page.getByRole("button", { name: /next/i }).click();
  }
  await expect(page.getByRole("heading", { name: "Review" })).toBeVisible();
  await page.goto("/profile");
  await expect(page.getByText(/^Checked: /)).toBeVisible();
});

test("a resume is read only after consent and nothing is added without review", async ({ page }) => {
  await newMember(page, ["python"]);
  await page.goto("/profile");
  await expect(page.locator('input[type="file"]')).toBeDisabled();
  await page.getByLabel(/I agree that my document/).check();
  await page.locator('input[type="file"]').setInputFiles("e2e/sample-resume.docx");
  const dialog = page.getByRole("dialog", { name: "Check what we found" });
  await expect(dialog).toBeVisible();
  await dialog.getByRole("checkbox", { name: /^React/ }).uncheck();
  await dialog.getByRole("button", { name: "Add to my profile" }).click();
  await expect(dialog).toBeHidden();
  await expect(page.getByLabel("Level for Docker")).toHaveValue("1");
  await expect(page.getByLabel("Level for React")).toHaveCount(0);
});

test("settings, alerts and account removal", async ({ page }) => {
  await newMember(page);
  await page.goto("/settings");
  await page.getByRole("button", { name: "Remote" }).click();
  await page.getByLabel("Also allowed to work in").selectOption("DE");
  await page.getByLabel("Preferred cities (optional)").selectOption("Chennai");
  await expect(page.getByRole("button", { name: "Remove Chennai" })).toBeVisible();
  await page.getByRole("button", { name: "Remove Germany" }).click();
  await expect(page.getByRole("button", { name: "Remove Germany" })).toHaveCount(0);
  await page.getByRole("button", { name: "Save settings" }).click();
  await expect(page.getByText("Settings saved.")).toBeVisible();
  await page.goto("/bookmarks?tab=alerts");
  await page.getByRole("button", { name: "Create an alert" }).click();
  await page.getByRole("button", { name: "Create alert" }).click();
  await expect(page.getByText(/compatibility 50 or higher/)).toBeVisible();
  await page.goto("/settings");
  await page.getByRole("button", { name: "Delete my account" }).click();
  await page.getByLabel("Your password").fill("wrong password");
  await page.getByRole("button", { name: "Delete everything" }).click();
  await expect(page.getByRole("dialog").getByRole("alert")).toBeVisible();
  await page.getByLabel("Your password").fill(PASSWORD);
  await page.getByRole("button", { name: "Delete everything" }).click();
  await expect(page.getByRole("link", { name: "Create account" })).toBeVisible();
});

test("private pages ask for a sign-in, jobs do not", async ({ page }) => {
  await page.goto("/progress");
  await expect(
    page
      .locator("main")
      .getByRole("link", { name: /sign in|create/i })
      .first(),
  ).toBeVisible();
  const jobs = (await (await page.request.get("/api/v1/jobs?limit=1")).json()) as { items: { id: string }[] };
  await page.goto(`/jobs/${jobs.items[0]?.id}`);
  await expect(page.getByRole("link", { name: "Original listing" })).toBeVisible();
  await page.goto("/admin");
  await expect(page.getByRole("heading", { name: "Administration" })).toHaveCount(0);
});

test("a server problem is explained and can be retried", async ({ page }) => {
  await newMember(page);
  let broken = true;
  await page.route("**/api/v1/dashboard", (route) => (broken ? route.fulfill({ status: 503, body: "" }) : route.continue()));
  await page.goto("/");
  await expect(page.getByText("The server is not available right now.")).toBeVisible();
  broken = false;
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByText("Continue your career journey")).toBeVisible();
});
