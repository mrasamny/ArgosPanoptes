import AxeBuilder from "@axe-core/playwright";
import { createHmac } from "node:crypto";
import { expect, test, type Page } from "@playwright/test";
import { E2E_PASSWORD } from "./global-setup";

/** RFC 6238 TOTP (SHA-1, 6 digits, 30 s) for the synthetic Administrator's secret. */
function totp(secret: string, offsetSteps = 1): string {
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
  let bits = "";
  for (const ch of secret.replace(/=+$/, "")) bits += alphabet.indexOf(ch).toString(2).padStart(5, "0");
  const key = Buffer.from((bits.match(/.{8}/g) ?? []).map((b) => parseInt(b, 2)));
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 30_000) + offsetSteps));
  const mac = createHmac("sha1", key).update(counter).digest();
  const offset = (mac[mac.length - 1] ?? 0) & 0x0f;
  const code = (mac.readUInt32BE(offset) & 0x7fffffff) % 1_000_000;
  return String(code).padStart(6, "0");
}

async function axe(page: Page) {
  if (test.info().project.name !== "chromium") return;
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations, JSON.stringify(results.violations, null, 2)).toEqual([]);
}

function admin() {
  const project = test.info().project.name.toUpperCase();
  const username = process.env[`E2E_ADMIN_${project}`];
  const secret = process.env[`E2E_ADMIN_SECRET_${project}`];
  if (!username || !secret) throw new Error("the global setup did not create the Administrator");
  return { username, secret };
}

test("an Administrator proves TOTP, then uses every Admin screen accessibly", async ({ page }) => {
  const { username, secret } = admin();
  await page.goto("/sign-in");
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Password").fill(E2E_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page.getByRole("heading", { name: "Two-step verification", level: 1 })).toBeVisible();
  await axe(page);
  await page.getByLabel("Six-digit code").fill(totp(secret));
  await page.getByRole("button", { name: "Verify" }).click();
  await expect(page.getByRole("heading", { name: /Welcome/, level: 1 })).toBeVisible();

  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Admin" }).click();
  await expect(page.getByRole("heading", { name: "Admin", level: 1 })).toBeVisible();
  await axe(page);

  const tag = `${test.info().project.name}-${Date.now() % 1_000_000}`;

  // Colleges, departments and programs (AC-04.4, AC-04.1).
  await page.goto("/admin/organization");
  await expect(page.getByRole("heading", { name: "Colleges, departments and programs", level: 1 })).toBeVisible();
  const unitForm = page.getByRole("form", { name: "Add college or department" });
  await unitForm.getByLabel("Code").fill(`C${tag}`.slice(0, 20));
  await unitForm.getByLabel("Name").fill(`College ${tag}`);
  await unitForm.getByRole("button", { name: "Add" }).click();
  await expect(page.getByRole("status")).toContainText(`College ${tag} was added.`);
  await axe(page);

  // Terms (AC-05.5).
  await page.goto("/admin/terms");
  await page.getByRole("button", { name: "Add term or session" }).click();
  const termForm = page.getByRole("form", { name: "Add term or session" });
  await termForm.getByLabel("Code").fill(`T${tag}`.slice(0, 20));
  await termForm.getByLabel("Name").fill(`Fall ${tag}`);
  await termForm.getByLabel("Sequence").fill(String(100_000 + (Date.now() % 1_000_000)));
  await termForm.getByLabel("Academic year").fill("2025-2026");
  await termForm.getByLabel("Start date").fill("2025-08-25");
  await termForm.getByLabel("End date").fill("2025-12-12");
  await termForm.getByRole("button", { name: "Add", exact: true }).click();
  await expect(page.getByRole("status")).toContainText(`Fall ${tag} was added.`);
  await expect(page.getByRole("rowheader", { name: `Fall ${tag}` })).toBeVisible();
  await axe(page);
  // A planned term's sequence can be corrected (REV-031 I2-002).
  const corrected = String(200_000 + (Date.now() % 1_000_000));
  await page.getByRole("button", { name: `Edit Fall ${tag}` }).click();
  const editForm = page.getByRole("form", { name: `Edit Fall ${tag}` });
  await axe(page);
  await editForm.getByLabel("Sequence").fill(corrected);
  await editForm.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("status")).toContainText(`Fall ${tag} was saved.`);
  await expect(page.getByRole("row", { name: new RegExp(`Fall ${tag}`) }).getByRole("cell").first()).toHaveText(corrected);

  // Users (AC-01.1, AC-01.5): the one-time password is shown once.
  await page.goto("/admin/users");
  await page.getByRole("button", { name: "Add user" }).click();
  await page.getByLabel("Display name").fill(`E2E Director ${tag}`);
  await page.getByLabel(/^Username/).fill(`e2e-dir-${tag}`);
  await page.getByRole("button", { name: "Create user" }).click();
  await expect(page.getByText("One-time password (shown only now):")).toBeVisible();
  await axe(page);
  await page.getByRole("link", { name: "Assign roles" }).click();
  await expect(page.getByRole("heading", { name: `E2E Director ${tag}`, level: 1 })).toBeVisible();
  await axe(page);

  for (const [path, heading] of [
    ["/admin/frameworks", "Frameworks"],
    ["/admin/settings", "Settings"],
    ["/admin/audit", "Audit log"],
  ] as const) {
    await page.goto(path);
    await expect(page.getByRole("heading", { name: heading, level: 1 })).toBeVisible();
    await axe(page);
  }
  await expect(page.getByRole("cell", { name: "user_created" }).first()).toBeVisible();
});
