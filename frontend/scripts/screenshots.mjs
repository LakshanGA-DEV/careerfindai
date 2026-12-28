// Takes the README screenshots of every feature from a running app: node scripts/screenshots.mjs OUTPUT_FOLDER
// It creates a sample account, so point it at a throwaway database only. The API has to run on this machine
// with the same DATABASE_URL, because the administration page needs an account with that role.
import { chromium } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { mkdirSync } from "node:fs";
import { join, resolve } from "node:path";

const folder = process.argv[2] ?? "../docs/screenshots";
const base = process.env.BASE_URL ?? "http://localhost:3000";
mkdirSync(folder, { recursive: true });

const browser = await chromium.launch({ channel: "chrome" });
const settings = { locale: "en-IN", timezoneId: "Asia/Kolkata" };
const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1.25, ...settings });
const page = await context.newPage();
page.setDefaultTimeout(30_000);

const shot = async (name, on = page) => {
  await on.waitForLoadState("networkidle");
  await on.waitForTimeout(2600); // numbers have counted up and charts are drawn
  await on.screenshot({ path: join(folder, `${name}.jpg`), type: "jpeg", quality: 82 });
  console.log(name);
};
const open = async (path, name) => {
  await page.goto(base + path);
  if (name) await shot(name);
};
/** Moves to a part of the page first, so that a long page shows the feature that is meant. */
const part = async (target, name, room = 40) => {
  await target.first().waitFor();
  await page.waitForLoadState("networkidle");
  for (let i = 0; i < 2; i++) {
    // Twice, because parts above can still load and push the page down.
    await target.first().evaluate((node, space) => window.scrollTo({ top: node.getBoundingClientRect().top + window.scrollY - space, behavior: "instant" }), room);
    await page.waitForTimeout(900);
  }
  await shot(name);
};
const heading = (name) => page.getByRole("heading", { name });
const call = async (path, data, method = "post") => {
  const response = await page.request[method](`${base}/api/v1${path}`, data === undefined ? {} : { data });
  if (!response.ok()) throw new Error(`${path}: ${response.status()} ${await response.text()}`);
  return response.status() === 204 ? null : response.json();
};
const read = (path) => call(path, undefined, "get");

// --- Start ---------------------------------------------------------------------------------------------------
await open("/");
await page.getByLabel("Target role").selectOption("ml-engineer");
await page.getByLabel("Experience").selectOption("fresher");
for (const skill of ["Python", "SQL", "Git"]) {
  await page.getByLabel("Your tech stack").fill(skill);
  await page.getByLabel("Your tech stack").press("Enter");
}
await page.locator("h1").click();
await shot("home");
await part(heading("Four steps from where you are"), "how-it-works", 60);
await page.evaluate(() => window.scrollTo({ top: 0, behavior: "instant" }));
await page.getByRole("button", { name: "Find My Path" }).click();
await page.waitForURL("**/signup**");
const email = `sample-${Date.now()}@example.com`;
await page.getByLabel("Name").fill("Sample Student");
await page.getByLabel("Email").fill(email);
await page.getByLabel("Password").fill("sample-account-only");
await shot("sign-up");
await page.getByRole("button", { name: "Create account" }).click();
await page.waitForURL((url) => url.pathname === "/match");
for (const [skill, level] of [
  ["python", 3],
  ["machine-learning", 2],
  ["pandas", 3],
  ["statistics", 2],
  ["docker", 1],
  ["rest-api", 2],
])
  await call(`/profile/skills/${skill}`, { skill, level }, "put");
await call("/profile/projects", { title: "Crop price forecast", description: "Forecasts weekly crop prices from public market data and serves them through a small API.", kind: "academic", skills: ["python", "machine-learning", "rest-api"] });

// --- Profile and resume --------------------------------------------------------------------------------------
await open("/profile", "profile");
await page.getByLabel(/I agree that my document/).check();
await page.locator('input[type="file"]').setInputFiles("e2e/sample-resume.docx");
const dialog = page.getByRole("dialog", { name: "Check what we found" });
await dialog.waitFor();
await shot("resume-review");
await dialog.getByRole("button", { name: "Not now" }).click();

// --- Jobs ----------------------------------------------------------------------------------------------------
await open("/match", "career-match");
await page.getByRole("button", { name: /Filters/ }).click();
await shot("filters");
const { picks } = await read("/dashboard");
const found = (await read("/matches?everywhere=true")).items.map((i) => i.job.id);
const job = picks[0]?.job.id ?? found[0]; // an Accessible or Target job when there is one
await open(`/jobs/${job}`, "job-detail");
await part(heading("How to raise this score"), "raise-score", 220);
await page.getByText("How this score is calculated").click();
await page.getByText("Preparation effort").click();
await part(page.getByText("How this score is calculated"), "score-explained");
const three = [...new Set([job, ...picks.map((p) => p.job.id), ...found])].slice(0, 3);
await open(`/compare?jobs=${three.join(",")}`, "compare");
await open("/market?role=software-engineer&country=all", "job-market");
await open("/companies", "companies");
const company = (await read(`/jobs/${job}`)).company.slug;
await open(`/companies/${company}`, "company");

// --- Learning ------------------------------------------------------------------------------------------------
await call(`/saved/${job}`, { is_target: true }, "put");
for (const id of three.slice(1)) await call(`/saved/${id}`, { is_target: false }, "put");
await call("/curriculum", {});
await open("/learn", "learning-plan");
await open("/learn/python", "lesson");
await open("/learn/gaps");
await part(heading("Skills that open the most jobs"), "skill-impact");
await part(heading("To learn"), "skill-gaps");
await part(heading("Projects that would prove it"), "project-ideas");
await open("/learn/planner");
await page.getByRole("button", { name: "Next week" }).click();
await shot("weekly-planner");
await open("/learn/python/check");
await page.getByRole("radio").first().check();
await shot("knowledge-check");
for (let i = 0; i < 5; i++) {
  await page.getByRole("button", { name: "Next" }).click();
  await page.waitForTimeout(700); // the last question slides away
  await page.getByRole("radio").nth(i % 4).check();
}
await page.getByRole("button", { name: "See my result" }).click();
await heading("Review").waitFor();
await shot("check-result");
await open("/learn/mistakes");
await page.getByRole("button", { name: "Show the answer" }).click();
await shot("mistakes");

// --- Interviews ----------------------------------------------------------------------------------------------
const ANSWERS = [
  [
    /overfit/i,
    "Overfitting means the model has learned noise, so it does well on training data and badly on new data. I compare training and validation error to spot the gap. Then I add data, regularise or choose a simpler model, and confirm with cross-validation because one split can mislead.",
  ],
  [/dictionary/i, "A list keeps order and gives access by index. Checking whether a value is inside means scanning, which is O(n). A dictionary maps a key to a value with average O(1) lookup, so I use it to find users by email, for example."],
  [/join/i, "INNER JOIN keeps only rows that match in both tables. LEFT JOIN keeps every row on the left and fills missing matches with NULL. For example, customers LEFT JOIN orders still shows customers with no orders."],
  [/yourself/i, "I am a second-year student who likes turning data into small tools. In my last project I built a crop price forecast with Python and served it through an API, which taught me to test before I trust a number. I want to join a team where I can grow as a machine learning engineer."],
  [
    /disagree|difficult|deadline|too much|learn|lead|feedback|decide|two teams/i,
    "During a college project our forecast was late and the demo was in five days. My task was the data part. I listed what was missing, suggested that we drop one chart, and split the rest so that each of us could work alone. As a result we finished one day early, and I learned to agree on the scope first.",
  ],
];
const start = async (mode) => {
  await page.goto(`${base}/interviews?mode=${mode}`);
  await page.getByRole("button", { name: "Start interview" }).click();
  await page.getByRole("timer").waitFor();
};
const finish = async () => {
  for (let i = 0; i < 15 && !(await page.getByRole("button", { name: "See my report" }).isVisible()); i++) {
    const question = await page.locator("h1").innerText();
    const answer =
      ANSWERS.find(([pattern]) => pattern.test(question))?.[1] ??
      "I would start from the goal and measure first, because a change without a baseline cannot be judged. Then I would try the simplest option, check the result against the baseline, and explain the trade-off to the team.";
    await page.getByLabel("Your answer").fill(answer);
    await page.getByRole("button", { name: "Submit answer" }).click();
    await page.waitForTimeout(900);
  }
  await page.getByRole("button", { name: "See my report" }).click();
  await page.getByText("Practice score").waitFor();
};
await open("/interviews?mode=technical");
await page.getByText("Options", { exact: true }).click();
await shot("interview-setup");
await start("technical");
await shot("mock-interview");
await finish();
await shot("interview-report");
await part(heading("Question by question"), "answer-feedback");
await start("behavioural");
await page.getByLabel("Your answer").fill(ANSWERS[3][1]);
await shot("behavioural-interview");
await finish();
const python = (...args) => execFileSync(process.env.PYTHON ?? "python", args, { cwd: resolve("../backend"), encoding: "utf8" });
const solutions = JSON.parse(python("-c", "import json; from app.data.coding_problems import PROBLEMS; print(json.dumps({p.function: p.solution for p in PROBLEMS}))"));
await start("coding");
while (!(await page.getByRole("button", { name: "See my report" }).isVisible())) {
  const code = page.getByLabel("Your Python code");
  await code.fill(solutions[/def (\w+)\(/.exec(await code.inputValue())[1]]);
  await page.getByRole("button", { name: "Run tests" }).click();
  await page.getByText(/tests passed/).waitFor({ timeout: 60_000 });
  if (await page.getByText("1 of 2", { exact: true }).isVisible()) await shot("coding-practice");
  await page.getByRole("button", { name: "Submit answer" }).click();
  await page.waitForTimeout(1200);
}
await page.getByRole("button", { name: "See my report" }).click();
await page.getByText("Practice score").waitFor();

// --- Keeping track -------------------------------------------------------------------------------------------
// Checks taken a few times, learning from each review, as a person would.
const known = {};
for (const skill of ["python", "sql", "git", "statistics"])
  for (let attempt = 0; attempt < 6; attempt++) {
    const check = await read(`/assessments/${skill}`);
    const answers = Object.fromEntries(check.questions.map((q) => [q.id, known[q.question] ?? q.options[0]]));
    const result = await call(`/assessments/${skill}`, { seed: check.seed, answers });
    for (const a of result.answers) known[a.question] = a.answer;
    if (result.passed) break;
  }
const plan = await read("/curriculum");
for (const topic of plan.phases[0].modules.slice(0, 2)) for (const lesson of topic.lessons.filter((l) => l.kind === "learn" || l.kind === "practise")) await call(`/lessons/${topic.skill}/${lesson.kind}`, { done: true, notes: "", link: "" }, "put");
for (const [index, id] of three.entries()) {
  const tracked = await call("/applications", { job_id: id, status: "applied" });
  if (index === 0) await call(`/applications/${tracked.id}`, { status: "interviewing", notes: "First call on Tuesday. Revise SQL joins." }, "patch");
}
await call("/alerts", { name: "Entry-level AI and data jobs", filters: { roles: ["ml-engineer", "ai-engineer", "data-scientist"], country: "IN", max_years: 2 }, min_score: 50 });
await open("/bookmarks", "saved-jobs");
await open("/bookmarks?tab=applications", "applications");
await open("/bookmarks?tab=alerts", "job-alerts");
await open("/progress", "progress");
await part(heading("Interview practice"), "progress-history");
await open(`/resume?job=${job}`);
await page.getByRole("button", { name: /compare/i }).last().click();
await heading("What to improve").or(page.getByText(/Weak wording|Unclear impact|Missing skills/)).first().waitFor();
await shot("resume-lab");
await open("/", "dashboard");
await page.keyboard.press("Control+k");
await page.keyboard.type("data");
await shot("search");
await page.keyboard.press("Escape");
await open("/settings", "settings");

const phone = await browser.newContext({ viewport: { width: 412, height: 860 }, deviceScaleFactor: 1.75, isMobile: true, hasTouch: true, ...settings, storageState: await context.storageState() });
const small = await phone.newPage();
for (const [path, name] of [
  ["/", "phone-home"],
  ["/match", "phone-match"],
  [`/jobs/${job}`, "phone-job"],
  ["/learn", "phone-plan"],
  ["/learn/mistakes", "phone-mistakes"],
  ["/market?role=software-engineer&country=all", "phone-market"],
]) {
  await small.goto(base + path);
  await shot(name, small);
}

python("-m", "app.cli", "make-admin", email);
await open("/admin", "administration");
await browser.close();
