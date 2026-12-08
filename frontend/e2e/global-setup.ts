import { execFileSync } from "node:child_process";
import { resolve } from "node:path";

export const E2E_PASSWORD = "Synthetic-e2e-passphrase-01";

/** Creates synthetic users in the development database for the end-to-end run. */
export default function globalSetup() {
  const root = resolve(import.meta.dirname, "../..");
  const tool = (name: string, ...args: string[]) =>
    execFileSync(
      "bash",
      ["-c", `set -a && . deploy/dev/.env && set +a && ARGOS_ENV=development ARGOS_DB_NAME=argos backend/.venv/bin/python tools/${name} ${args.join(" ")}`],
      { cwd: root, encoding: "utf8" },
    ).trim();
  const run = (...args: string[]) => tool("e2e_user.py", ...args);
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
    // An instructor with two sections, and a third section taught by someone else (I-5).
    process.env[`E2E_EVIDENCE_${project}`] = tool("e2e_section.py", E2E_PASSWORD);
    // A separate course for the mapping journey (I-6), so the journeys can run in parallel.
    process.env[`E2E_MAPPING_${project}`] = tool("e2e_section.py", E2E_PASSWORD);
    // And one for the reports journey (I-7).
    process.env[`E2E_REPORTS_${project}`] = tool("e2e_section.py", E2E_PASSWORD);
    // And one, in a program with a Director, for the workflow journey (I-8).
    process.env[`E2E_WORKFLOW_${project}`] = tool("e2e_section.py", E2E_PASSWORD, "--workflow");
    // And one, whose program has a PLO and a period, for findings and export (I-9).
    process.env[`E2E_FINDINGS_${project}`] = tool("e2e_section.py", E2E_PASSWORD, "--findings");
    // And one whose evidence a correction below 5 removes (I-10).
    process.env[`E2E_PURGE_${project}`] = tool("e2e_section.py", E2E_PASSWORD);
  }
}
