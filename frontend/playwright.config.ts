import { defineConfig, devices } from "@playwright/test";

/**
 * E2E config. Starts BOTH the FastAPI backend (uvicorn, from the repo root) and
 * the Next.js dev server, then runs specs against http://localhost:3000.
 *
 * Dev mode (not a production build) is intentional: React hydration mismatches
 * and SSR runtime errors surface as console errors in dev — exactly the class of
 * bug that slipped past `next build` + `pytest` and was only caught by running
 * the app by hand. These specs make that automatic.
 */
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: 1,
  reporter: process.env.CI ? "github" : "list",
  timeout: 30_000,
  expect: { timeout: 10_000 },
  use: {
    baseURL: "http://localhost:3000",
    trace: "on-first-retry",
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
  ],
  webServer: [
    {
      // FastAPI backend — run from the repo root.
      command: "python3 -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000",
      cwd: "..",
      url: "http://127.0.0.1:8000/ready",
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
      stdout: "pipe",
      stderr: "pipe",
    },
    {
      // Next.js dev server pointed at the local API.
      command: "npm run dev",
      env: { NEXT_PUBLIC_API_URL: "http://localhost:8000" },
      url: "http://localhost:3000",
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
      stdout: "pipe",
      stderr: "pipe",
    },
  ],
});
