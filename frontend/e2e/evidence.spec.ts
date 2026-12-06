import AxeBuilder from "@axe-core/playwright";
import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import { expect, test, type Page } from "@playwright/test";
import { E2E_PASSWORD } from "./global-setup";

/** I-5: an instructor adds anonymous evidence, and the privacy cases of plan §10.2a that a
 * browser can execute. Every request the browser sends is captured (the test environment's
 * stand-in for the reverse proxy's capture), and afterwards the database, the backend log
 * and new temporary files are searched for the seeded value. Synthetic data only. */

const SEED = "7.3141";
const ROOT = resolve(import.meta.dirname, "../..");

async function axe(page: Page) {
  if (test.info().project.name !== "chromium") return;
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations, JSON.stringify(results.violations, null, 2)).toEqual([]);
}

function world() {
  const value = process.env[`E2E_EVIDENCE_${test.info().project.name.toUpperCase()}`];
  if (!value) throw new Error("the global setup did not create the sections");
  const [username = "", a = "", b = "", other = ""] = value.split(" ");
  return { username, a, b, other };
}

async function signIn(page: Page, username: string) {
  await page.goto("/");
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Password").fill(E2E_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { level: 1, name: /Welcome|Home/ })).toBeVisible();
}

/** Every request body the page sends, as a reverse proxy would capture it. */
function capture(page: Page) {
  const sent: string[] = [];
  page.on("request", (r) => sent.push(`${r.method()} ${r.url()} ${r.postData() ?? ""}`));
  return sent;
}

function search(value: string, since: number): string {
  try {
    return execFileSync(
      "bash",
      ["-c", `set -a && . deploy/dev/.env && set +a && ARGOS_ENV=development ARGOS_DB_NAME=argos backend/.venv/bin/python tools/privacy_search.py ${value} --since ${since} --log .e2e/backend.log`],
      { cwd: ROOT, encoding: "utf8" },
    );
  } catch (err) {
    const out = (err as { stdout?: string }).stdout ?? "";
    throw new Error(`the seeded value was found: ${out}`, { cause: err });
  }
}

/** Whether browser storage holds the value, or any IndexedDB database or cache exists
 * (AC-13.11: file contents never reach browser storage). Runs in the page. */
async function storageHolds(page: Page, value: string) {
  return page.evaluate(async (needle) => {
    const w = globalThis as unknown as {
      localStorage: Record<string, string>;
      sessionStorage: Record<string, string>;
      indexedDB?: { databases?: () => Promise<unknown[]> };
      caches?: { keys: () => Promise<string[]> };
    };
    const local = JSON.stringify({ ...w.localStorage }) + JSON.stringify({ ...w.sessionStorage });
    const dbs = w.indexedDB?.databases ? await w.indexedDB.databases() : [];
    const caches = w.caches ? await w.caches.keys() : [];
    return local.includes(needle) || dbs.length > 0 || caches.length > 0;
  }, value);
}

const csv = (rows: string[]) =>
  Buffer.from(["instrument,instrument_type,evidence_type,group_graded,assessment_date,component,level,component_type,max_score,min_score,score,count,exclusion", ...rows].join("\n"));

test("an instructor enters, previews, saves and corrects anonymous evidence accessibly (I-5)", async ({ page }) => {
  const w = world();
  await signIn(page, w.username);
  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Assessments" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Assessments" })).toBeVisible();
  await axe(page);
  await page.goto(`/assessments/${w.a}`);
  await expect(page.getByRole("heading", { name: "1 Evidence" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Download the template (CSV)" })).toBeVisible();
  await axe(page);

  // Manual entry (AC-14.6): a rubric total entered as a frequency table.
  await page.getByRole("button", { name: "Enter scores by hand" }).click();
  await page.getByLabel(/^Instrument/).fill("Oral presentation");
  await page.getByLabel("Type").selectOption("project");
  await page.getByLabel(/^Name/).fill("Overall score");
  await page.getByLabel("Kind").selectOption("rubric_total");
  await page.getByLabel(/^Maximum/).fill("4");
  await page.getByLabel(/^Minimum/).fill("1");
  await page.getByLabel("Score 1").fill("4");
  await page.getByLabel("Count 1").fill("6");
  await page.getByRole("button", { name: "Add a score row" }).click();
  await page.getByLabel("Score 2").fill("3");
  await page.getByLabel("Count 2").fill("9");
  await axe(page);
  await page.getByRole("button", { name: "Continue" }).click();
  // No preview until a count of at least 5 is accepted (AC-14.7).
  await page.getByLabel(/^Eligible students/).fill("4");
  await expect(page.getByText("The count cannot be lower than the 15 scores entered for Overall score.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Preview" })).toHaveCount(0);
  await page.getByLabel(/^Eligible students/).fill("20");
  await page.getByRole("button", { name: "Preview" }).click();
  await expect(page.getByRole("heading", { name: "Preview (not yet saved)" })).toBeVisible();
  await expect(page.getByRole("cell", { name: "15", exact: true })).toBeVisible();
  await axe(page);
  await page.getByRole("button", { name: "Save evidence" }).click();
  await expect(page.getByText("Evidence saved: Oral presentation.")).toBeVisible();
  await expect(page.getByRole("table", { name: "Oral presentation: saved components" })).toBeVisible();
  await axe(page);

  // The same evidence again through the standardized file adds nothing (AC-16.1).
  const same = csv(["Oral presentation,project,direct,no,,Overall score,total,rubric_total,4,1,3,9,", "Oral presentation,,,,,Overall score,,,,,4,6,"]);
  await page.getByLabel("Choose a CSV file").setInputFiles({ name: "same.csv", mimeType: "text/csv", buffer: same });
  await page.getByLabel(/^Eligible students/).fill("20");
  await page.getByRole("button", { name: "Preview" }).click();
  await expect(page.getByText("This matches what is already saved. Nothing will change.")).toBeVisible();
  await page.getByRole("button", { name: "Save evidence" }).click();
  await expect(page.getByText(/Nothing was changed/)).toBeVisible();

  // A regrade replaces the saved scores after the user confirms (AC-16.2).
  const regrade = csv(["Oral presentation,project,direct,no,,Overall score,total,rubric_total,4,1,3,8,", "Oral presentation,,,,,Overall score,,,,,4,7,"]);
  await page.getByLabel("Choose a CSV file").setInputFiles({ name: "regrade.csv", mimeType: "text/csv", buffer: regrade });
  await page.getByLabel(/^Eligible students/).fill("20");
  await page.getByRole("button", { name: "Preview" }).click();
  await expect(page.getByText("This changes saved evidence.")).toBeVisible();
  await expect(page.getByRole("radio", { name: /Replace the saved scores/ })).toBeChecked();
  await axe(page);
  await page.getByRole("button", { name: "Save evidence" }).click();
  await expect(page.getByText("Evidence saved: Oral presentation.")).toBeVisible();
  await expect(page.getByRole("cell", { name: /version 2/ })).toBeVisible();

  // Another instructor's section is refused and discloses nothing (AC-03.1).
  await page.goto(`/assessments/${w.other}`);
  await expect(page.getByText("You do not have permission for this action.")).toBeVisible();
  await expect(page.getByLabel("Choose a CSV file")).toHaveCount(0);
});

test("an anonymous upload with no declaration keeps nothing but the withheld record (AC-13.12 case 3)", async ({ page }) => {
  const w = world();
  const since = Math.floor(Date.now() / 1000) - 1;
  const sent = capture(page);
  await signIn(page, w.username);
  await page.goto(`/assessments/${w.b}`);
  const seeded = csv([`Seeded quiz,quiz,direct,no,,Total,total,score,10,,${SEED},4,`, "Seeded quiz,,,,,Total,,,,,9,3,"]);
  await page.getByLabel("Choose a CSV file").setInputFiles({ name: "seeded.csv", mimeType: "text/csv", buffer: seeded });
  await expect(page.getByText("Instruments in this file: Seeded quiz")).toBeVisible();
  await expect(page.locator("body")).not.toContainText(SEED);
  await page.getByRole("button", { name: "Record as withheld" }).click();
  await expect(page.getByText(/The instruments were recorded as withheld: Seeded quiz/)).toBeVisible();
  await expect(page.getByText("Evidence withheld (fewer than 5 students).").first()).toBeVisible();
  expect(sent.filter((s) => s.includes(SEED))).toEqual([]);
  expect(sent.some((s) => s.startsWith("POST") && s.includes("/withheld") && s.includes("Seeded quiz"))).toBe(true);
  expect(await storageHolds(page, SEED)).toBe(false);
  search(SEED, since);
});

test("an import abandoned by closing the browser during parsing sends nothing (AC-13.12 case 2)", async ({ browser }) => {
  const w = world();
  const since = Math.floor(Date.now() / 1000) - 1;
  const context = await browser.newContext();
  const page = await context.newPage();
  const sent = capture(page);
  await signIn(page, w.username);
  await page.goto(`/assessments/${w.b}`);
  // A large seeded file, so parsing is still under way when the browser closes.
  const rows = Array.from({ length: 40_000 }, (_, i) => `Seeded exam,exam,direct,no,,Q${i % 200},item,question,10,,${SEED},1,`);
  const input = page.getByLabel("Choose a CSV file");
  await input.setInputFiles({ name: "large.csv", mimeType: "text/csv", buffer: csv(rows) });
  await context.close();
  expect(sent.filter((s) => s.includes(SEED))).toEqual([]);
  expect(sent.filter((s) => s.startsWith("POST") && /evidence|withheld/.test(s))).toEqual([]);
  search(SEED, since);
});
