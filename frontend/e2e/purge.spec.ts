import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { E2E_PASSWORD } from "./global-setup";

/** I-10: an instructor's corrected import shows fewer than 5 eligible students on a section
 * with saved evidence; the dedicated confirmation (UI design §6.9) removes it, and the
 * section shows the server's state (§7.5). The development server runs in local-only mode, so
 * the correction is recorded at once. Each screen and dialog is checked for accessibility.
 * Synthetic data only. */

async function axe(page: Page) {
  if (test.info().project.name !== "chromium") return;
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations, JSON.stringify(results.violations, null, 2)).toEqual([]);
}

const HEADER =
  "instrument,instrument_type,evidence_type,group_graded,assessment_date,component,level,component_type,max_score,min_score,score,count,exclusion";
const csv = (...rows: string[]) => Buffer.from([HEADER, ...rows].join("\n"));

test("a correction below 5 students removes the section's evidence, accessibly (I-10)", async ({ page }) => {
  const value = process.env[`E2E_PURGE_${test.info().project.name.toUpperCase()}`];
  if (!value) throw new Error("the global setup did not create the purge section");
  const [instructor = "", unit = ""] = value.split(" ");

  await page.goto("/");
  await page.getByLabel("Username").fill(instructor);
  await page.getByLabel("Password").fill(E2E_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { level: 1, name: /Welcome/ })).toBeVisible();

  // Evidence for 5 eligible students is saved.
  await page.goto(`/assessments/${unit}`);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(" · ");
  const label = ((await page.getByRole("heading", { level: 1 }).textContent()) ?? "").split(" · ")[0] ?? "";
  await page.getByLabel("Choose a CSV file").setInputFiles({ name: "exam.csv", mimeType: "text/csv", buffer: csv("Exam,exam,direct,no,,Total,total,score,10,,8,3,", "Exam,,,,,Total,,,,,6,2,") });
  await page.getByLabel(/^Eligible students/).fill("5");
  await page.getByRole("button", { name: "Preview" }).click();
  await page.getByRole("button", { name: "Save evidence" }).click();
  await expect(page.getByText("Evidence saved: Exam.")).toBeVisible();

  // The corrected import: one student was withdrawn, 4 eligible remain.
  await page.getByLabel("Choose a CSV file").setInputFiles({ name: "exam.csv", mimeType: "text/csv", buffer: csv("Exam,exam,direct,no,,Total,total,score,10,,8,3,", "Exam,,,,,Total,,,,,6,1,") });
  await page.getByLabel(/^Eligible students/).fill("4");
  await page.getByRole("button", { name: "Record and close" }).click();

  const dialog = page.getByRole("alertdialog", { name: "This correction shows fewer than 5 eligible students." });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByText(new RegExp(`All evidence for ${label}, in every version, will be permanently removed`))).toBeVisible();
  await axe(page);
  await expect(dialog.getByRole("button", { name: "Remove evidence" })).toBeDisabled();
  await dialog.getByLabel(`Type ${label} to confirm`).fill(label);
  await dialog.getByRole("button", { name: "Remove evidence" }).click();

  await expect(page.getByText(/^Correction recorded\. The section's evidence has been removed\.$/)).toBeVisible();
  await expect(page.getByText("Evidence removed after a correction (fewer than 5 students).")).toBeVisible();
  await expect(page.getByText("Correction recorded", { exact: true })).toBeVisible();
  // The instrument remains (it holds no values) but has no saved evidence to list.
  await expect(page.getByRole("table", { name: "Exam: saved components" })).toHaveCount(0);
  await axe(page);
});
