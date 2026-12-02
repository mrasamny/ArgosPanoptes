import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page, type TestInfo } from "@playwright/test";
import { E2E_PASSWORD } from "./global-setup";

/** axe-core checks the rendered DOM and ARIA tree, which do not depend on the browser engine,
 * so it runs on Chromium only. Under axe, headless Firefox tabs crashed on the CI runner
 * ("Page crashed"); Firefox still runs every functional check. */
async function axe(page: Page, info: TestInfo = test.info()) {
  if (info.project.name !== "chromium") return;
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations, JSON.stringify(results.violations, null, 2)).toEqual([]);
}

function env(name: string): string {
  const value = process.env[name];
  if (!value) throw new Error(`${name} was not set by the global setup`);
  return value;
}

async function signIn(page: Page, username: string, password = E2E_PASSWORD) {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
}

test("sign-in page has no accessibility violations", async ({ page }) => {
  await page.goto("/sign-in");
  await expect(page).toHaveTitle("Sign in — Argos Program Assessment");
  await axe(page);
});

test("a failed sign-in shows one message, accessibly", async ({ page }) => {
  await signIn(page, env("E2E_USER"), "Not-the-right-passphrase");
  await expect(page.getByRole("alert")).toContainText("Sign-in failed");
  await axe(page);
});

test("sign in, use the shell, sign out", async ({ page, context }) => {
  await signIn(page, env("E2E_USER"));
  await expect(page.getByRole("heading", { name: /Welcome, Synthetic E2E User/ })).toBeVisible();
  await expect(page).toHaveTitle("Home — Argos Program Assessment");
  const cookie = (await context.cookies()).find((c) => c.name.endsWith("argos_session"));
  expect(cookie?.httpOnly).toBe(true);
  expect(cookie?.secure).toBe(true);
  expect(cookie?.sameSite).toBe("Lax");
  await axe(page);
  await page.getByRole("button", { name: /Account menu/ }).click();
  await page.getByRole("menuitem", { name: "Sign out" }).click();
  await expect(page.getByText("You have signed out.")).toBeVisible();
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
});

test("keyboard only: skip link and sign-in", async ({ page }) => {
  await page.goto("/sign-in");
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Username")).toBeFocused();
  await page.keyboard.type(env("E2E_USER"));
  await page.keyboard.press("Tab");
  await page.keyboard.type(E2E_PASSWORD);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: /Welcome/ })).toBeVisible();
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to main content" })).toBeFocused();
});

test("a required password change comes first", async ({ page }) => {
  await signIn(page, env("E2E_USER_MUST_CHANGE"));
  await expect(page.getByRole("heading", { name: "Change password" })).toBeVisible();
  await axe(page);
});
