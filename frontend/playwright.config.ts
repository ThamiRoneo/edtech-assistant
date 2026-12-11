import { defineConfig, devices } from "@playwright/test";

const isCI = !!process.env.CI;
// Dedicated port so E2E never attaches to an unrelated dev server on :3000.
const PORT = process.env.E2E_PORT || "3100";
const BASE_URL = process.env.BASE_URL || `http://localhost:${PORT}`;

export default defineConfig({
  timeout: 60_000,
  testDir: "./tests/e2e",
  fullyParallel: true,
  forbidOnly: isCI,
  retries: isCI ? 2 : 0,
  workers: isCI ? 1 : undefined,
  reporter: isCI
    ? [["github"], ["html", { outputFolder: "playwright-report", open: "never" }]]
    : [["list"], ["html", { outputFolder: "playwright-report", open: "never" }]],
  expect: {
    // First-hit route compiles in `next dev` can be slow.
    timeout: 15_000,
  },
  use: {
    baseURL: BASE_URL,
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
    actionTimeout: 10_000,
    navigationTimeout: 30_000,
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
  ],
  // Skip starting a local server when BASE_URL points at a deployed env.
  // Production build+start (not `next dev`): dev on-demand compiles plus
  // Clerk's external JS made page loads slow/flaky under test.
  webServer: process.env.BASE_URL
    ? undefined
    : {
    command: `pnpm build && pnpm exec next start -p ${PORT}`,
    url: BASE_URL,
    // Never reuse: an existing server on this port might be another app.
    reuseExistingServer: false,
    timeout: 600_000,
    env: {
      // Deterministic backend target for E2E: the demo-token fetch fails
      // fast locally and DemoGate renders the app shell regardless.
      NEXT_PUBLIC_API_URL: "http://localhost:8000/api/v1",
      // App-shell specs run unauthenticated against the demo path; the
      // backend demo-token mint simply fails and DemoGate renders anyway.
      NEXT_PUBLIC_DEMO_MODE: "true",
      // Locally, frontend/.env.local supplies real Clerk keys. In CI there
      // is no .env.local, so fall back to the same dummy key used by the
      // lint/build workflow. Real keys in the environment still win.
      ...(isCI
        ? {
            NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY:
              process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY ||
              "pk_test_Y2xlcmsuZXhhbXBsZS5jb20k",
          }
        : {}),
    },
  },
});
