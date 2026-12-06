import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { E2E_PASSWORD } from "./global-setup";

/** I-6: an instructor maps evidence to CLOs (with a mode change), reviews the preliminary
 * results, checks the submit checklist, and copies the mappings to a second section.
 * Synthetic data only. */

async function axe(page: Page) {
  if (test.info().project.name !== "chromium") return;
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations, JSON.stringify(results.violations, null, 2)).toEqual([]);
}

function world() {
  const value = process.env[`E2E_MAPPING_${test.info().project.name.toUpperCase()}`];
  if (!value) throw new Error("the global setup did not create the sections");
  const [username = "", a = "", b = ""] = value.split(" ");
  return { username, a, b };
}

const CSV = Buffer.from(
  [
    "instrument,instrument_type,evidence_type,group_graded,assessment_date,component,level,component_type,max_score,min_score,score,count,exclusion",
    "Exam,exam,direct,no,,Total,total,score,10,,8,6,",
    "Exam,,,,,Total,,,,,6,4,",
    "Exam,,,,,Q1,item,question,2,,2,5,",
    "Exam,,,,,Q1,,,,,1,5,",
    "Exam,,,,,Q2,item,question,2,,2,10,",
  ].join("\n"),
);

async function addEvidence(page: Page, unit: string) {
  await page.goto(`/assessments/${unit}`);
  await page.getByLabel("Choose a CSV file").setInputFiles({ name: "exam.csv", mimeType: "text/csv", buffer: CSV });
  await page.getByLabel(/^Eligible students/).fill("12");
  await page.getByRole("button", { name: "Preview" }).click();
  await page.getByRole("button", { name: "Save evidence" }).click();
  await expect(page.getByText("Evidence saved: Exam.")).toBeVisible();
}

test("an instructor maps, reviews and copies mappings accessibly (I-6)", async ({ page }) => {
  const w = world();
  await page.goto("/");
  await page.getByLabel("Username").fill(w.username);
  await page.getByLabel("Password").fill(E2E_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { level: 1, name: /Welcome|Home/ })).toBeVisible();
  await addEvidence(page, w.a);

  // Step 2: Total mode by default; the total is mapped by checkbox and saved at once.
  await page.getByRole("tab", { name: /2 Mapping/ }).click();
  await expect(page.getByRole("heading", { name: "2 Mapping" })).toBeVisible();
  await page.getByRole("checkbox", { name: "Map Total to CLO 1" }).check();
  await expect(page.getByText("Saved: Total to CLO 1 mapped.")).toBeVisible();
  await axe(page);

  // AC-18.2: switching to individual questions asks first, then removes the mapping.
  await page.getByRole("radio", { name: "Individual questions or criteria" }).click();
  const dialog = page.getByRole("alertdialog", { name: /Switch Exam to individual questions/ });
  await expect(dialog.getByText(/removes its 1 current mapping/)).toBeVisible();
  await axe(page);
  await dialog.getByRole("button", { name: "Switch and remove mappings" }).click();
  await expect(page.getByRole("checkbox", { name: "Map Q1 to CLO 1" })).toBeVisible();
  await expect(page.getByRole("checkbox", { name: "Map Total to CLO 1" })).toHaveCount(0);
  await page.getByRole("checkbox", { name: "Map Q1 to CLO 1" }).check();
  await expect(page.getByText("Saved: Q1 to CLO 1 mapped.")).toBeVisible();
  await page.getByRole("checkbox", { name: "Map Q2 to CLO 2" }).check();
  await expect(page.getByText("Saved: Q2 to CLO 2 mapped.")).toBeVisible();

  // Step 3 (AC-20.1): Q1 is 5 × 5.00 and 5 × 2.50, so CLO 1 is 3.75; Q2 gives CLO 2 5.00.
  await page.getByRole("tab", { name: /3 Review/ }).click();
  await expect(page.getByText("Preliminary: these results are not official until the assessment is finalized.")).toBeVisible();
  await expect(page.getByText("Preliminary attainment 3.75 of 5")).toBeVisible();
  await expect(page.getByText("Preliminary attainment 5.00 of 5")).toBeVisible();
  await axe(page);

  // Step 4: the checklist; nothing blocks.
  await page.getByRole("tab", { name: /4 Submit/ }).click();
  await expect(page.getByText(/Nothing blocks submission/)).toBeVisible();
  await axe(page);

  // US-19: the second section copies the mappings, after a proposal.
  await addEvidence(page, w.b);
  await page.getByRole("tab", { name: /2 Mapping/ }).click();
  await page.getByRole("button", { name: "Copy mappings from another section…" }).click();
  const copy = page.getByRole("dialog", { name: "Copy mappings from another section" });
  await copy.getByRole("radio", { name: /-01 \(2 mappings\)/ }).check();
  await copy.getByRole("button", { name: "Show what will be copied" }).click();
  await expect(copy.getByText("2 mappings will be added. Your existing mappings are kept.")).toBeVisible();
  await axe(page);
  await copy.getByRole("button", { name: "Copy 2 mappings" }).click();
  await expect(copy.getByText("2 mappings were copied. Your existing mappings were kept.")).toBeVisible();
  await copy.getByRole("button", { name: "Close" }).click();
  await expect(page.getByRole("checkbox", { name: "Map Q1 to CLO 1" })).toBeChecked();
  await expect(page.getByRole("checkbox", { name: "Map Q2 to CLO 2" })).toBeChecked();
});
