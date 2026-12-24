// Takes the README screenshots from a running app: node scripts/screenshots.mjs OUTPUT_FOLDER
// It creates a sample account, so point it at a throwaway database only.
import { chromium } from "@playwright/test";
import { mkdirSync } from "node:fs";
import { join } from "node:path";

const folder = process.argv[2] ?? "../docs/screenshots";
const base = process.env.BASE_URL ?? "http://localhost:3000";
mkdirSync(folder, { recursive: true });

const browser = await chromium.launch({ channel: "chrome" });
const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1.5, locale: "en-IN", timezoneId: "Asia/Kolkata" });
const page = await context.newPage();
const shot = async (name, on = page) => {
  await on.waitForLoadState("networkidle");
  await on.waitForTimeout(2600); // numbers have counted up and charts are drawn
  await on.screenshot({ path: join(folder, `${name}.jpg`), type: "jpeg", quality: 88 });
  console.log(name);
};
const open = async (path, name) => {
  await page.goto(base + path);
  if (name) await shot(name);
};
const post = async (path, data, method = "post") => {
  const response = await page.request[method](`${base}/api/v1${path}`, { data });
  if (!response.ok()) throw new Error(`${path}: ${response.status()} ${await response.text()}`);
  return response.status() === 204 ? null : response.json();
};

await open("/");
await page.getByLabel("Target role").selectOption("ml-engineer");
await page.getByLabel("Experience").selectOption("fresher");
for (const skill of ["Python", "SQL", "Git"]) {
  await page.getByLabel("Your tech stack").fill(skill);
  await page.getByLabel("Your tech stack").press("Enter");
}
await page.locator("h1").click();
await shot("home");
await page.getByRole("button", { name: "Find My Path" }).click();
await page.waitForURL("**/signup**");
await page.getByLabel("Name").fill("Sample Student");
await page.getByLabel("Email").fill(`sample-${Date.now()}@example.com`);
await page.getByLabel("Password").fill("sample-account-only");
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
  await post(`/profile/skills/${skill}`, { skill, level }, "put");
await post("/profile/projects", { title: "Crop price forecast", description: "Forecasts weekly crop prices from public market data and serves them through a small API.", kind: "academic", skills: ["python", "machine-learning", "rest-api"] });
await open("/match", "career-match");

// The first recommendation, which is an Accessible or Target job when there is one.
const job = (await (await page.request.get(`${base}/api/v1/dashboard`)).json()).picks[0].job.id;
await open(`/jobs/${job}`, "job-detail");
await post(`/saved/${job}`, { is_target: true }, "put");
await post("/curriculum", {});
await open("/learn", "learning-plan");
await open("/learn/gaps", "skill-gaps");
await open("/learn/planner");
await page.getByRole("button", { name: "Next week" }).click();
await shot("weekly-planner");
await open("/companies", "companies");

const ANSWERS = [
  [
    /overfit/i,
    "Overfitting means the model has learned noise, so it does well on training data and badly on new data. I compare training and validation error to spot the gap. Then I add data, regularise or choose a simpler model, and confirm with cross-validation because one split can mislead.",
  ],
  [/dictionary/i, "A list keeps order and gives access by index. Checking whether a value is inside means scanning, which is O(n). A dictionary maps a key to a value with average O(1) lookup, so I use it to find users by email, for example."],
  [/join/i, "INNER JOIN keeps only rows that match in both tables. LEFT JOIN keeps every row on the left and fills missing matches with NULL. For example, customers LEFT JOIN orders still shows customers with no orders."],
];
const start = async (mode) => {
  await page.goto(`${base}/interviews?mode=${mode}`);
  await page.getByRole("button", { name: "Start interview" }).click();
  await page.getByRole("timer").waitFor();
};
await start("technical");
await shot("mock-interview");
for (let i = 0; i < 15 && !(await page.getByRole("button", { name: "See my report" }).isVisible()); i++) {
  const question = await page.locator("h1").innerText();
  const answer =
    ANSWERS.find(([pattern]) => pattern.test(question))?.[1] ??
    "I would start from the goal and measure first, because a change without a baseline cannot be judged. Then I would try the simplest option, check the result against the baseline, and explain the trade-off to the team.";
  await page.getByLabel("Your answer").fill(answer);
  await page.getByRole("button", { name: "Submit answer" }).click();
  await page.waitForTimeout(700);
}
await page.getByRole("button", { name: "See my report" }).click();
await page.getByText("Practice score").waitFor();
await shot("interview-report");
await start("coding");
await page.getByRole("button", { name: "Run tests" }).click();
await page.getByText(/tests passed/).waitFor({ timeout: 60_000 });
await shot("coding-practice");
// Checks taken a few times, learning from each review, as a person would.
const known = {};
for (const skill of ["python", "sql", "git", "statistics"])
  for (let attempt = 0; attempt < 6; attempt++) {
    const check = await (await page.request.get(`${base}/api/v1/assessments/${skill}`)).json();
    const answers = Object.fromEntries(check.questions.map((q) => [q.id, known[q.question] ?? q.options[0]]));
    const result = await post(`/assessments/${skill}`, { seed: check.seed, answers });
    for (const a of result.answers) known[a.question] = a.answer;
    if (result.passed) break;
  }
const plan = await (await page.request.get(`${base}/api/v1/curriculum`)).json();
for (const topic of plan.phases[0].modules.slice(0, 2)) for (const lesson of topic.lessons.filter((l) => l.kind === "learn" || l.kind === "practise")) await post(`/lessons/${topic.skill}/${lesson.kind}`, { done: true, notes: "", link: "" }, "put");
await open("/progress", "progress");
await open("/", "dashboard");
await page.keyboard.press("Control+k");
await page.keyboard.type("data");
await shot("search");
await page.keyboard.press("Escape");

const phone = await browser.newContext({ viewport: { width: 412, height: 860 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: "en-IN", timezoneId: "Asia/Kolkata", storageState: await context.storageState() });
const small = await phone.newPage();
for (const [path, name] of [
  ["/", "phone-home"],
  [`/jobs/${job}`, "phone-job"],
  ["/learn", "phone-plan"],
]) {
  await small.goto(base + path);
  await shot(name, small);
}
await browser.close();
