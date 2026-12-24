import { defineConfig, devices } from "@playwright/test";
import { existsSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

// The browser tests use their own empty database and recorded listings, never a real one.
const backend = resolve(__dirname, "../backend");
const local = join(backend, ".venv/bin/python");
const python = process.env.PYTHON ?? (existsSync(local) ? local : "python");
const data = (process.env.E2E_DATA ??= mkdtempSync(join(tmpdir(), "careerforge-e2e-")));

export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  expect: { timeout: 10_000 },
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: { actionTimeout: 15_000, baseURL: "http://127.0.0.1:3000", channel: "chrome", locale: "en-IN", timezoneId: "Asia/Kolkata", trace: "retain-on-failure" },
  projects: [
    { name: "desktop", use: { viewport: { width: 1440, height: 900 } } },
    { name: "phone", use: { ...devices["Pixel 7"], channel: "chrome" }, testMatch: /responsive/ },
  ],
  webServer: [
    { command: `${python} scripts/replay_server.py tests/fixtures/providers 9101`, cwd: backend, port: 9101 },
    {
      command: `${python} -m app.cli migrate && ${python} -m uvicorn app.main:app --port 8000`,
      cwd: backend,
      url: "http://127.0.0.1:8000/health/ready",
      env: { DATABASE_URL: `sqlite:///${data}/e2e.db`, STORAGE_DIR: `${data}/files`, DEMO_DATA: "true", PROVIDER_REPLAY_URL: "http://127.0.0.1:9101", LLM_BASE_URL: "", LLM_MODEL: "" },
    },
    { command: "npx next start -p 3000", url: "http://127.0.0.1:3000" },
  ],
});
