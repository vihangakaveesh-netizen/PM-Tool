import { defineConfig, devices } from "@playwright/test";

/**
 * E2E configuration for the PM Tool frontend.
 *
 * Prerequisites: the FastAPI backend must be reachable (Vite proxies `/api` to
 * http://127.0.0.1:8000 in dev) with `SEED_DEMO_DATA=true` so the demo admin and
 * demo project exist.
 *
 * Set `E2E_BASE_URL` to test an already-deployed frontend; the local dev server
 * is then not started.
 */
const externalBaseUrl = process.env.E2E_BASE_URL;
const baseURL = externalBaseUrl || "http://127.0.0.1:5173";

export default defineConfig({
  testDir: "./e2e",
  timeout: 120_000,
  expect: { timeout: 30_000 },
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: 1,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: externalBaseUrl
    ? undefined
    : {
        command: "npm run dev -- --host 127.0.0.1 --port 5173",
        url: "http://127.0.0.1:5173",
        reuseExistingServer: !process.env.CI,
        timeout: 120_000,
      },
});
