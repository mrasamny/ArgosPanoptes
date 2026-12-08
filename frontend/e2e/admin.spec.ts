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

function admin(journey = "") {
  const project = test.info().project.name.toUpperCase();
  const username = process.env[`E2E_ADMIN_${journey}${project}`];
  const secret = process.env[`E2E_ADMIN_SECRET_${journey}${project}`];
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
    ["/admin/system", "System status"],
    ["/admin/audit", "Audit log"],
  ] as const) {
    await page.goto(path);
    await expect(page.getByRole("heading", { name: heading, level: 1 })).toBeVisible();
    await axe(page);
  }
  await expect(page.getByRole("cell", { name: "user_created" }).first()).toBeVisible();
});

test("an Administrator maintains the curriculum accessibly (I-3)", async ({ page }) => {
  const { username, secret } = admin("CURRICULUM_");
  await page.goto("/sign-in");
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Password").fill(E2E_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByLabel("Six-digit code").fill(totp(secret));
  await page.getByRole("button", { name: "Verify" }).click();
  await expect(page.getByRole("heading", { name: /Welcome/, level: 1 })).toBeVisible();

  // Structure through the API (created through the screens in the Admin journey).
  const tag = `${test.info().project.name.slice(0, 2)}${Date.now() % 1_000_000}`;
  const csrf = (await (await page.request.get("/api/v1/auth/session")).json()).csrf_token as string;
  const post = async (path: string, data: unknown) => {
    const r = await page.request.post(path, { data, headers: { "X-CSRF-Token": csrf } });
    expect(r.status(), await r.text()).toBe(201);
    return (await r.json()) as { id: number };
  };
  const college = await post("/api/v1/org-units", { unit_type: "college", code: `K${tag}`, name: `College ${tag}` });
  const dept = await post("/api/v1/org-units", { unit_type: "department", code: `D${tag}`, name: `Computing ${tag}`, parent_id: college.id });
  const program = await post("/api/v1/programs", { code: `P${tag}`, name: `Program ${tag}`, level: "undergraduate", owning_unit_id: dept.id });
  await post("/api/v1/terms", {
    code: `F${tag}`,
    name: `Fall ${tag}`,
    term_type: "fall",
    academic_year: "2025-2026",
    start_date: "2025-08-25",
    end_date: "2025-12-12",
    sequence: 300_000_000 + (Date.now() % 1_000_000),
    submission_deadline: null,
  });
  const termLabel = `Fall ${tag} (F${tag})`;

  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Curriculum" }).click();
  await expect(page.getByRole("heading", { name: "Curriculum", level: 1 })).toBeVisible();
  await axe(page);

  // A course included in the program's curriculum, pending assignment (AC-06.1, AC-06.5).
  await page.getByRole("link", { name: /Courses and CLOs/ }).click();
  await page.getByRole("button", { name: "Add course" }).click();
  const courseForm = page.getByRole("form", { name: "Add course" });
  await courseForm.getByLabel("Subject").fill(`S${tag}`.slice(0, 10));
  await courseForm.getByLabel("Number").fill("201");
  await courseForm.getByLabel("Title").fill("Synthetic Structures");
  await courseForm.getByLabel("Owning unit").selectOption({ label: `Computing ${tag}` });
  await courseForm.getByLabel("First effective term").selectOption({ label: termLabel });
  await courseForm.getByLabel("Include in curriculum of").selectOption({ label: `Program ${tag} (P${tag})` });
  await axe(page);
  await courseForm.getByRole("button", { name: "Add course" }).click();
  await expect(page.getByRole("status")).toContainText("pending assignment");
  await axe(page);

  // CLOs on the course page (AC-08.3).
  await page.getByRole("link", { name: `S${tag}`.slice(0, 10).toUpperCase() + " 201" }).click();
  await page.getByLabel("In effect for").selectOption({ label: termLabel });
  await page.getByRole("button", { name: "Add CLO" }).click();
  const cloForm = page.getByRole("form", { name: "Add CLO" });
  await cloForm.getByLabel("Code").fill("CLO 1");
  await cloForm.getByLabel("Description").fill("Synthetic course outcome.");
  await cloForm.getByLabel("Effective from").selectOption({ label: termLabel });
  await cloForm.getByRole("button", { name: "Add" }).click();
  await expect(page.getByRole("rowheader", { name: "CLO 1" })).toBeVisible();
  await axe(page);
  await page.getByRole("button", { name: "Change CLO 1" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await axe(page);
  await page.getByRole("dialog").getByRole("button", { name: "Cancel" }).click();

  // A PLO on the program page (AC-07.4), then the map (AC-10.1) and gap analysis (AC-10.2).
  await page.goto(`/curriculum/programs/${program.id}`);
  await page.getByLabel("In effect for").selectOption({ label: termLabel });
  await page.getByRole("button", { name: "Add PLO" }).click();
  const ploForm = page.getByRole("form", { name: "Add PLO" });
  await ploForm.getByLabel("Code").fill("PLO 1");
  await ploForm.getByLabel("Title").fill("Synthetic program outcome");
  await ploForm.getByLabel("Description").fill("Synthetic description.");
  await ploForm.getByLabel("Effective from").selectOption({ label: termLabel });
  await ploForm.getByRole("button", { name: "Add" }).click();
  await expect(page.getByRole("rowheader", { name: "Synthetic program outcome" })).toBeVisible();
  await axe(page);
  for (const tab of ["Targets", "Performance categories", "Expected evidence"]) {
    await page.getByRole("link", { name: tab, exact: true }).click();
    await expect(page.getByRole("heading", { name: tab, level: 2 })).toBeVisible();
    await axe(page);
  }

  await page.getByRole("link", { name: "CLO→PLO map and gap analysis" }).click();
  await page.getByLabel("Map for").selectOption({ label: termLabel });
  const cell = page.getByRole("checkbox", { name: /CLO 1 mapped to PLO 1/ });
  await expect(page.getByRole("region", { name: "Gap analysis" })).toContainText("PLO 1");
  await axe(page);
  await cell.click();
  await page.getByRole("dialog").getByLabel("Effective from").selectOption({ label: termLabel });
  await page.getByRole("dialog").getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("status")).toContainText("is now mapped to PLO 1");
  await expect(cell).toBeChecked();
  await expect(page.getByRole("region", { name: "Gap analysis" })).toContainText("Every PLO is mapped.");
  await axe(page);

  await page.goto("/curriculum/confirmations");
  await expect(page.getByRole("heading", { name: "Mappings needing confirmation", level: 1 })).toBeVisible();
  await axe(page);
});

test("an Administrator sets up sections and instructors accessibly (I-4)", async ({ page }) => {
  const { username, secret } = admin("SECTIONS_");
  await page.goto("/sign-in");
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Password").fill(E2E_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByLabel("Six-digit code").fill(totp(secret));
  await page.getByRole("button", { name: "Verify" }).click();
  await expect(page.getByRole("heading", { name: /Welcome/, level: 1 })).toBeVisible();

  // Structure through the API: a program, a term and a course in its curriculum.
  const tag = `${test.info().project.name.slice(0, 2)}${Date.now() % 1_000_000}`;
  const csrf = (await (await page.request.get("/api/v1/auth/session")).json()).csrf_token as string;
  const post = async (path: string, data: unknown) => {
    const r = await page.request.post(path, { data, headers: { "X-CSRF-Token": csrf } });
    expect(r.status(), await r.text()).toBe(201);
    return (await r.json()) as { id: number };
  };
  const college = await post("/api/v1/org-units", { unit_type: "college", code: `Q${tag}`, name: `College ${tag}` });
  const dept = await post("/api/v1/org-units", { unit_type: "department", code: `R${tag}`, name: `Dept ${tag}`, parent_id: college.id });
  const program = await post("/api/v1/programs", { code: `W${tag}`, name: `Program ${tag}`, level: "undergraduate", owning_unit_id: dept.id });
  const term = await post("/api/v1/terms", {
    code: `X${tag}`,
    name: `Term ${tag}`,
    term_type: "fall",
    academic_year: "2025-2026",
    start_date: "2025-08-25",
    end_date: "2025-12-12",
    sequence: 400_000_000 + (Date.now() % 1_000_000),
    submission_deadline: null,
  });
  const subject = `Z${tag}`.slice(0, 10).toUpperCase();
  await post("/api/v1/courses", {
    subject,
    number: "201",
    title: "Synthetic Sections",
    credits: "3",
    owning_unit_id: dept.id,
    first_effective_term_id: term.id,
    inclusions: [{ program_id: program.id, effective_from_term_id: term.id, requirement: "required" }],
  });
  const termLabel = `Term ${tag} (X${tag})`;

  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Sections" }).click();
  await page.getByLabel("Term", { exact: true }).selectOption({ label: termLabel });
  await axe(page);
  await page.getByRole("button", { name: "Add section" }).click();
  const form = page.getByRole("form", { name: "Add section" });
  await form.getByLabel("Course").selectOption({ label: `${subject} 201 Synthetic Sections` });
  await form.getByLabel("Section number").fill("01");
  await axe(page);
  await form.getByRole("button", { name: "Add" }).click();
  await expect(page.getByRole("status")).toContainText(`${subject} 201-01 was added`);
  await axe(page);

  // AC-01.2: create an instructor account from the assign dialog; its password shows once.
  await page.getByRole("link", { name: `${subject} 201-01` }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText(`${subject} 201-01`);
  await axe(page);
  await page.getByRole("button", { name: "Assign instructor" }).click();
  await page.getByRole("button", { name: "Create instructor account" }).click();
  await page.getByLabel("Display name").fill(`E2E Instructor ${tag}`);
  await page.getByLabel(/^Username/).fill(`e2e-inst-${tag}`);
  await axe(page);
  await page.getByRole("button", { name: "Create and assign" }).click();
  await expect(page.getByText("One-time password (shown only now):")).toBeVisible();
  await axe(page);
  await page.getByRole("button", { name: "Done" }).click();
  await expect(page.getByText(`E2E Instructor ${tag} (e2e-inst-${tag})`)).toBeVisible();

  // AC-11.4: not required, with a reason; AC-11.5: the progress view.
  await page.getByRole("button", { name: "Mark assessment not required" }).click();
  await page.getByRole("dialog").getByLabel(/Reason/).fill("Synthetic reason.");
  await axe(page);
  await page.getByRole("dialog").getByRole("button", { name: "Mark not required" }).click();
  await expect(page.getByText("Not required: Synthetic reason.")).toBeVisible();

  for (const tab of ["Groups", "Instructors", "Progress"]) {
    await page.goto(`/sections?tab=${tab.toLowerCase()}`);
    await page.getByLabel("Term", { exact: true }).selectOption({ label: termLabel });
    await expect(page.getByRole("heading", { name: tab, level: 2 })).toBeVisible();
    await axe(page);
  }
  await expect(page.getByRole("heading", { name: "Not required (1)" })).toBeVisible();
});
