import { execFileSync } from "node:child_process";
import { resolve } from "node:path";

export const E2E_PASSWORD = "Synthetic-e2e-passphrase-01";

/** Creates synthetic users in the development database for the end-to-end run. */
export default function globalSetup() {
  const root = resolve(import.meta.dirname, "../..");
  const run = (...args: string[]) =>
    execFileSync(
      "bash",
      ["-c", `set -a && . deploy/dev/.env && set +a && ARGOS_ENV=development ARGOS_DB_NAME=argos backend/.venv/bin/python tools/e2e_user.py ${args.join(" ")}`],
      { cwd: root, encoding: "utf8" },
    ).trim();
  process.env.E2E_USER = run(E2E_PASSWORD);
  process.env.E2E_USER_MUST_CHANGE = run(E2E_PASSWORD, "--must-change");
  // One Administrator per browser project: a TOTP step can be used only once (replay refusal).
  // Each journey that signs an Administrator in has its own, so journeys can run in parallel.
  for (const project of ["CHROMIUM", "FIREFOX"]) {
    for (const journey of ["", "CURRICULUM_", "SECTIONS_"]) {
      const [username, secret] = run(E2E_PASSWORD, "--admin").split(" ");
      process.env[`E2E_ADMIN_${journey}${project}`] = username;
      process.env[`E2E_ADMIN_SECRET_${journey}${project}`] = secret;
    }
  }
}
