import { defineConfig, devices } from "@playwright/test";

// End-to-end tests against the real API and the development database (synthetic data only).
// Plain HTTP is allowed only on localhost in development (architecture §17.2a).
// Its log is kept in ../.e2e/backend.log, which the privacy cases search (plan §10.2a).
export const BACKEND_LOG = "../.e2e/backend.log";
// The development server's purge ledger (I-10) lives beside the development database, in
// deploy/dev/var; local-only mode records a correction at once.
const ledger =
  "mkdir -p ../deploy/dev/var/ledger ../deploy/dev/var/mirror ../deploy/dev/var/state && " +
  "ARGOS_LEDGER_DIR=../deploy/dev/var/ledger ARGOS_LEDGER_MIRROR_DIR=../deploy/dev/var/mirror " +
  "ARGOS_STATE_DIR=../deploy/dev/var/state ARGOS_BACKUP_MODE=local_only ";
const backend =
  "mkdir -p ../.e2e && set -a && . ../deploy/dev/.env && set +a && " +
  ledger +
  "ARGOS_ENV=development ARGOS_DB_NAME=argos " +
  `../backend/.venv/bin/flask --app 'argos.api:create_app()' run --host 127.0.0.1 --port 5050 2>&1 | tee -a ${BACKEND_LOG}`;

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  retries: process.env.CI ? 1 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: process.env.CI ? "github" : "list",
  globalSetup: "./e2e/global-setup.ts",
  use: { baseURL: "http://localhost:5173", trace: "retain-on-failure" },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
    { name: "firefox", use: { ...devices["Desktop Firefox"] } },
  ],
  webServer: [
    { command: backend, url: "http://127.0.0.1:5050/api/v1/health", reuseExistingServer: !process.env.CI, timeout: 60_000 },
    { command: "npm run dev", url: "http://localhost:5173", reuseExistingServer: !process.env.CI, timeout: 60_000 },
  ],
});
