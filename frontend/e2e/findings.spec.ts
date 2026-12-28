import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { E2E_PASSWORD } from "./global-setup";

/** I-9: the Director records a finding on a PLO result of the program report, exports the
 * program's preliminary package, and finds the finding on Home and on "Your findings". Each
 * screen and dialog is checked for accessibility. Synthetic data only. */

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

test("a Director records a finding and exports the program's package, accessibly (I-9)", async ({ page, browser }) => {
  const value = process.env[`E2E_FINDINGS_${test.info().project.name.toUpperCase()}`];
  if (!value) throw new Error("the global setup did not create the findings sections");
  const parts = value.split(" ");
  const [instructor = "", unit = ""] = parts;
  const director = parts.at(-1) ?? "";

  // The instructor's evidence (6 × 4.00, 4 × 3.00 = 3.60), mapped to CLO 1, which maps to PLO 1.
  await signIn(page, instructor);
  await page.goto(`/assessments/${unit}`);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(" · ");
  const termName = ((await page.getByRole("heading", { level: 1 }).textContent()) ?? "").split(" · ").pop() ?? "";
  await page.getByLabel("Choose a CSV file").setInputFiles({ name: "exam.csv", mimeType: "text/csv", buffer: CSV });
  await page.getByLabel(/^Eligible students/).fill("10");
  await page.getByRole("button", { name: "Preview" }).click();
  await page.getByRole("button", { name: "Save evidence" }).click();
  await expect(page.getByText("Evidence saved: Exam.")).toBeVisible();
  await page.getByRole("tab", { name: /2 Mapping/ }).click();
  await page.getByRole("checkbox", { name: "Map Total to CLO 1" }).check();
  await expect(page.getByText("Saved: Total to CLO 1 mapped.")).toBeVisible();

  // The Director: the program report, preliminary.
  const context = await browser.newContext({ acceptDownloads: true });
  const other = await context.newPage();
  await signIn(other, director);
  await other.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Reports" }).click();
  await other.getByLabel("Term").selectOption({ label: termName });
  // Wait for each filter to take effect, as the report journey does: the address keeps them.
  await other.getByRole("radio", { name: /Preliminary/ }).click();
  await expect(other.getByRole("radio", { name: /Preliminary/ })).toBeChecked();
  await other.getByLabel("Program").selectOption({ index: 1 });
  await expect(other.getByRole("heading", { name: /Program report .* PRELIMINARY/ })).toBeVisible();
  const card = other.getByRole("article").filter({ has: other.getByRole("heading", { name: /^PLO 1 / }) });
  await expect(card.getByText("3.60 of 5")).toBeVisible();

  // A finding on PLO 1 (UI design §12): the warning, the link, then the saved finding.
  await card.getByRole("button", { name: "Findings (0)" }).click();
  const panel = other.getByRole("dialog", { name: /^Findings · PLO 1/ });
  await expect(panel.getByText(/Do not include student names/)).toBeVisible();
  await expect(panel.getByText(/A new finding is linked to the preliminary results/)).toBeVisible();
  await axe(other);
  await panel.getByLabel(/New finding/).fill("Exam results meet the target; keep the review sessions.");
  await panel.getByRole("button", { name: "Save" }).click();
  await expect(panel.getByText("The finding was saved.")).toBeVisible();
  await expect(panel.getByText("Exam results meet the target; keep the review sessions.")).toBeVisible();
  await panel.getByRole("button", { name: "Close" }).click();
  await expect(card.getByRole("button", { name: "Findings (1)" })).toBeVisible();

  // The export (UI design §13): preliminary, labelled before download.
  await other.getByRole("button", { name: "Export…" }).click();
  const dialog = other.getByRole("dialog", { name: /^Export · / });
  await expect(dialog.getByRole("radio", { name: /^Current preliminary results/ })).toBeChecked();
  await expect(dialog.getByText(/Preliminary: every file is labelled preliminary/)).toBeVisible();
  await axe(other);
  const download = other.waitForEvent("download");
  await dialog.getByRole("button", { name: "Download ZIP" }).click();
  expect((await download).suggestedFilename()).toMatch(/_preliminary_\d{8}\.zip$/);

  // Home lists it; "Your findings" shows it with its link (UI design §5.1).
  await other.goto("/");
  await expect(other.getByRole("heading", { name: "Recent findings you wrote (1)" })).toBeVisible();
  // The sections above it load separately and move the link when they arrive: wait for them.
  await expect(other.getByRole("heading", { level: 2, name: /^Your tasks \(\d+\)$/ })).toBeVisible();
  await expect(other.getByRole("heading", { level: 2, name: /^Program reports · / })).toBeVisible();
  await other.getByRole("link", { name: "All findings" }).click();
  await expect(other.getByRole("heading", { level: 1, name: "Your findings" })).toBeVisible();
  await expect(other.getByText(/linked to preliminary results for/)).toBeVisible();
  await axe(other);
  await context.close();
});
