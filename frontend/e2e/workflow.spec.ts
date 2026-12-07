import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { E2E_PASSWORD } from "./global-setup";

/** I-8: an instructor submits a section from the workspace; the Director of the course's
 * responsible program finds it on their task list and in the review queue and finalizes it.
 * Each screen is checked for accessibility. Synthetic data only. */

async function axe(page: Page) {
  if (test.info().project.name !== "chromium") return;
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations, JSON.stringify(results.violations, null, 2)).toEqual([]);
}

async function signIn(page: Page, username: string) {
  await page.goto("/");
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Password").fill(E2E_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { level: 1, name: /Welcome/ })).toBeVisible();
}

const CSV = Buffer.from(
  [
    "instrument,instrument_type,evidence_type,group_graded,assessment_date,component,level,component_type,max_score,min_score,score,count,exclusion",
    "Exam,exam,direct,no,,Total,total,score,10,,8,6,",
    "Exam,,,,,Total,,,,,6,4,",
  ].join("\n"),
);

test("an instructor submits and the Director finalizes, accessibly (I-8)", async ({ page, browser }) => {
  const value = process.env[`E2E_WORKFLOW_${test.info().project.name.toUpperCase()}`];
  if (!value) throw new Error("the global setup did not create the workflow sections");
  const parts = value.split(" ");
  const [instructor = "", unit = ""] = parts;
  const director = parts.at(-1) ?? "";

  // The instructor's task list names the section (AC-27.7).
  await signIn(page, instructor);
  await expect(page.getByRole("heading", { name: /^Your tasks \(\d+\)$/ })).toBeVisible();
  await expect(page.getByRole("link", { name: "Start assessment" }).first()).toBeVisible();
  await axe(page);

  // Evidence, mapping, then Step 4: submit with a note, after confirming (UI design §6.8).
  await page.goto(`/assessments/${unit}`);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(" · ");
  const label = ((await page.getByRole("heading", { level: 1 }).textContent()) ?? "").split(" · ")[0] ?? "";
  await page.getByLabel("Choose a CSV file").setInputFiles({ name: "exam.csv", mimeType: "text/csv", buffer: CSV });
  await page.getByLabel(/^Eligible students/).fill("10");
  await page.getByRole("button", { name: "Preview" }).click();
  await page.getByRole("button", { name: "Save evidence" }).click();
  await expect(page.getByText("Evidence saved: Exam.")).toBeVisible();
  await page.getByRole("tab", { name: /2 Mapping/ }).click();
  await page.getByRole("checkbox", { name: "Map Total to CLO 1" }).check();
  await expect(page.getByText("Saved: Total to CLO 1 mapped.")).toBeVisible();
  await page.getByRole("tab", { name: /4 Submit/ }).click();
  await page.getByRole("textbox", { name: /Note to your Director/ }).fill("Ready for review.");
  await page.getByRole("button", { name: "Submit for review" }).click();
  await expect(page.getByRole("alertdialog", { name: `Submit ${label} for review?` })).toBeVisible();
  await axe(page);
  await page.getByRole("button", { name: "Submit", exact: true }).click();
  await expect(page.getByText(`${label} was submitted for review.`)).toBeVisible();
  await expect(page.getByText(/^Submitted on .*\. Its evidence cannot change unless it is returned\.$/)).toBeVisible();
  await axe(page);

  // The Director: the task, the review queue, then Finalize after confirming (UI design §8).
  const context = await browser.newContext();
  const other = await context.newPage();
  await signIn(other, director);
  await other.getByRole("link", { name: "Open review queue" }).click();
  await expect(other.getByRole("heading", { level: 1, name: /^Review queue/ })).toBeVisible();
  await expect(other.getByRole("table", { name: "Submitted assessments" })).toBeVisible();
  await axe(other);
  await other.getByRole("row", { name: new RegExp(label) }).getByRole("link", { name: "Review" }).click();
  await expect(other.getByText("Note to the Director: Ready for review.")).toBeVisible();
  await other.getByRole("button", { name: "Finalize…" }).click();
  await expect(other.getByRole("alertdialog", { name: `Finalize ${label}?` })).toBeVisible();
  await axe(other);
  await other.getByRole("button", { name: "Finalize", exact: true }).click();
  await expect(other.getByText(`${label} was finalized. Its results are official.`)).toBeVisible();
  await other.getByText(/^History/).click();
  await expect(other.getByRole("table", { name: "Workflow history" })).toContainText("Submitted → Finalized");
  await axe(other);
  await context.close();
});
