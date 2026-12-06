import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { E2E_PASSWORD } from "./global-setup";

/** I-7: an instructor opens the course report for their course, preliminary, with its result
 * card, charts and tables, checked for accessibility. Synthetic data only. */

async function axe(page: Page) {
  if (test.info().project.name !== "chromium") return;
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations, JSON.stringify(results.violations, null, 2)).toEqual([]);
}

const CSV = Buffer.from(
  [
    "instrument,instrument_type,evidence_type,group_graded,assessment_date,component,level,component_type,max_score,min_score,score,count,exclusion",
    "Exam,exam,direct,no,,Total,total,score,10,,8,6,",
    "Exam,,,,,Total,,,,,6,4,",
  ].join("\n"),
);

test("an instructor reads the preliminary course report accessibly (I-7)", async ({ page }) => {
  const value = process.env[`E2E_REPORTS_${test.info().project.name.toUpperCase()}`];
  if (!value) throw new Error("the global setup did not create the sections");
  const [username = "", unit = ""] = value.split(" ");
  await page.goto("/");
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Password").fill(E2E_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { level: 1, name: /Welcome|Home/ })).toBeVisible();

  // Evidence (6 × 4.00, 4 × 3.00) mapped by its total to CLO 1.
  await page.goto(`/assessments/${unit}`);
  // The heading names the term once the section has loaded: "label · course · term".
  await expect(page.getByRole("heading", { level: 1 })).toContainText(" · ");
  const heading = (await page.getByRole("heading", { level: 1 }).textContent()) ?? "";
  const termName = heading.split(" · ").pop() ?? "";
  await page.getByLabel("Choose a CSV file").setInputFiles({ name: "exam.csv", mimeType: "text/csv", buffer: CSV });
  await page.getByLabel(/^Eligible students/).fill("10");
  await page.getByRole("button", { name: "Preview" }).click();
  await page.getByRole("button", { name: "Save evidence" }).click();
  await expect(page.getByText("Evidence saved: Exam.")).toBeVisible();
  await page.getByRole("tab", { name: /2 Mapping/ }).click();
  await page.getByRole("checkbox", { name: "Map Total to CLO 1" }).check();
  await expect(page.getByText("Saved: Total to CLO 1 mapped.")).toBeVisible();

  // Reports: the term, preliminary results, the course.
  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Reports" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Reports" })).toBeVisible();
  await page.getByLabel("Term").selectOption({ label: termName });
  await page.getByRole("radio", { name: /Preliminary/ }).click();
  await expect(page.getByRole("radio", { name: /Preliminary/ })).toBeChecked();
  await page.getByLabel("Course").selectOption({ index: 1 });
  await expect(page.getByRole("heading", { name: /Course report .* PRELIMINARY/ })).toBeVisible();
  // CLO 1 has the exam (6 × 4.00, 4 × 3.00 = 3.60); CLO 2 has no evidence.
  const clo1 = page.getByRole("article").filter({ has: page.getByRole("heading", { name: /^CLO 1 / }) });
  await expect(clo1.getByText("3.60 of 5")).toBeVisible();
  const clo2 = page.getByRole("article").filter({ has: page.getByRole("heading", { name: /^CLO 2 / }) });
  await expect(clo2.getByText("Not assessed: no evidence mapped for this term")).toBeVisible();
  await axe(page);
  for (const name of ["Distribution", "Actual versus target", "Contributions", "How this was calculated"]) {
    await clo1.getByText(name, { exact: true }).click();
  }
  await expect(page.getByRole("table", { name: /^Distribution:/ })).toBeVisible();
  await axe(page);
});
