import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App, makeQueryClient } from "../App";
import { setCsrfToken } from "../api/client";
import { session, stubFetch, type FakeRoute } from "../test/fetch";

/** I-10: a correction showing fewer than 5 eligible students on a section with saved evidence
 * (BR-R08; UI design §6.9, §7.5); the banner, Home and system status (§4.1, §5.3, §10.8).
 * Synthetic data only. */

const SEED = "7.3141";

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App client={makeQueryClient()} />
    </MemoryRouter>,
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
  setCsrfToken(null);
});

const INSTRUCTOR = session({ is_instructor: true, navigation: ["home", "assessments", "reports"] });
const ADMIN = session({ mfa_satisfied: true, roles: [{ role: "administrator" }], navigation: ["home", "admin"] });
const NONE = { state: null, requested_at: null, recorded_at: null };
const UNIT = {
  id: 81,
  unit_kind: "section",
  label: "CSC 330-01",
  course_id: 5,
  subject: "CSC",
  course_number: "330",
  course_title: "Algorithms",
  pending_assignment: false,
  term_id: 9,
  term_code: "FA2025",
  term_name: "Fall 2025",
  section_id: 51,
  section_group_id: null,
  status: "in_progress",
  instructors: [{ id: 7, display_name: "A. Rivera", username: "arivera" }],
  can_import: true,
  can_map: true,
  correction: NONE,
};
const EVIDENCE = { instruments: [], declaration: null, withheld: [] };
const CSV = [
  "instrument,instrument_type,evidence_type,group_graded,assessment_date,component,level,component_type,max_score,min_score,score,count,exclusion",
  `Exam,exam,direct,no,,Total,total,score,10,,${SEED},3,`,
  "Exam,,,,,Total,,,,,9,1,",
].join("\n");

function unitRoutes(unit: Record<string, unknown>, tasks: unknown[] = []): FakeRoute[] {
  return [
    { method: "GET", path: "/api/v1/auth/session", status: 200, body: INSTRUCTOR },
    { method: "GET", path: "/api/v1/units/81", status: 200, body: unit },
    { method: "GET", path: "/api/v1/units/81/evidence", status: 200, body: EVIDENCE },
    { method: "GET", path: "/api/v1/tasks", status: 200, body: tasks },
    { method: "GET", path: "/api/v1/notices", status: 200, body: tasks },
  ];
}

describe("a correction below 5 students (UI design §6.9)", () => {
  it("opens the dedicated confirmation, requires the typed name, and reports the server's state", async () => {
    const calls = stubFetch([
      ...unitRoutes(UNIT),
      {
        method: "POST",
        path: "/api/v1/units/81/withheld",
        status: 409,
        body: { type: "about:blank", title: "Conflict", status: 409, detail: "This section already has saved evidence.", code: "correction_required" },
      },
      { method: "POST", path: "/api/v1/units/81/corrections", status: 201, body: { state: "awaiting_receipt", requested_at: "2026-12-08T10:00:00", recorded_at: null } },
    ]);
    renderAt("/assessments/81");
    const user = userEvent.setup();
    await user.upload(await screen.findByLabelText("Choose a CSV file"), new File([CSV], "scores.csv", { type: "text/csv" }));
    await user.type(await screen.findByLabelText(/^Eligible students/), "4");
    await user.click(screen.getByRole("button", { name: "Record and close" }));

    const dialog = await screen.findByRole("alertdialog", { name: "This correction shows fewer than 5 eligible students." });
    expect(within(dialog).getByText(/All evidence for CSC 330-01, in every version, will be permanently removed/)).toBeInTheDocument();
    expect(within(dialog).getByText(/This cannot be undone\./)).toBeInTheDocument();
    const remove = within(dialog).getByRole("button", { name: "Remove evidence" });
    expect(remove).toBeDisabled();
    await user.type(within(dialog).getByLabelText("Type CSC 330-01 to confirm"), "CSC 330");
    expect(remove).toBeDisabled();
    await user.type(within(dialog).getByLabelText("Type CSC 330-01 to confirm"), "-01");
    await user.click(remove);

    expect(await screen.findByText(/Correction not yet recorded\. The section is hidden from all results\..*normally within 15 minutes/)).toBeInTheDocument();
    const posts = calls.filter((c) => c.method === "POST");
    expect(posts.map((c) => c.path)).toEqual(["/api/v1/units/81/withheld", "/api/v1/units/81/corrections"]);
    expect(JSON.parse(posts[1]?.body ?? "{}")).toEqual({ instrument_names: ["Exam"], confirmation: "CSC 330-01" });
    // Only names left the browser: no score, count or distribution.
    expect(calls.some((c) => c.body?.includes(SEED))).toBe(false);
  });

  it("cancelling sends nothing more and keeps the evidence", async () => {
    const calls = stubFetch([
      ...unitRoutes(UNIT),
      { method: "POST", path: "/api/v1/units/81/withheld", status: 409, body: { type: "about:blank", title: "Conflict", status: 409, code: "correction_required" } },
    ]);
    renderAt("/assessments/81");
    const user = userEvent.setup();
    await user.upload(await screen.findByLabelText("Choose a CSV file"), new File([CSV], "scores.csv", { type: "text/csv" }));
    await user.type(await screen.findByLabelText(/^Eligible students/), "4");
    await user.click(screen.getByRole("button", { name: "Record and close" }));
    const dialog = await screen.findByRole("alertdialog");
    await user.click(within(dialog).getByRole("button", { name: "Cancel" }));
    expect(screen.queryByRole("alertdialog")).toBeNull();
    expect(calls.filter((c) => c.method === "POST")).toHaveLength(1);
  });
});

describe("the correction's state, as the server reports it (UI design §7.5)", () => {
  it.each([
    ["awaiting_receipt", "Correction not yet recorded", /off-server copy is confirmed/],
    ["awaiting_local_write", "Correction not yet recorded", /could not be recorded on this server yet/],
    ["recorded", "Correction recorded", /evidence has been removed/],
  ])("shows %s on the section", async (state, title, text) => {
    const correction = { state, requested_at: "2026-12-08T10:00:00", recorded_at: state === "recorded" ? "2026-12-08T10:01:00" : null };
    stubFetch(unitRoutes({ ...UNIT, correction }));
    renderAt("/assessments/81");
    expect(await screen.findByText(title)).toBeInTheDocument();
    expect(screen.getByText(text)).toBeInTheDocument();
  });

  it("the banner and the task list name a correction not yet recorded", async () => {
    const task = {
      kind: "correction",
      text: "CSC 330-01 (Fall 2025): correction not yet recorded",
      link: "/assessments/81",
      unit_id: 81,
      detail: "The section is hidden from all results. The correction is protected once the off-server copy is confirmed, normally within 15 minutes.",
      due: null,
      overdue: false,
      count: null,
    };
    stubFetch([...unitRoutes(UNIT, [task]), { method: "GET", path: "/api/v1/assessments", status: 200, body: [] }, { method: "GET", path: "/api/v1/findings/mine", status: 200, body: [] }]);
    renderAt("/");
    expect(await screen.findByText("A correction is not yet recorded.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open the section" })).toHaveAttribute("href", "/assessments/81");
    expect(await screen.findByText("CSC 330-01 (Fall 2025): correction not yet recorded")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open section" })).toHaveAttribute("href", "/assessments/81");
  });
});

describe("system status for Administrators (UI design §10.8)", () => {
  const STATUS = {
    configured: true,
    mode: "pull",
    receipt: { seq: 4, signed_at: "2026-12-08T09:00:00Z", accepted_at: "2026-12-08T09:00:05Z", last_backup: "argos-20261208T020000Z.sql.age" },
    receipt_rejected: null,
    ledger: { records: 4, head: 4, mirror_complete: true, error: null },
    corrections: [{ unit_id: 81, label: "CSC 330-01", term_name: "Fall 2025", requested_by: 7, requested_at: "2026-12-08T07:00:00", state: "awaiting_receipt", alert: true }],
    startup: { at: "2026-12-08T06:00:00Z", open: true, reason: null, restore: false, purges_completed: 0, purges_waiting: 1 },
    backups: { count: 14, latest: "argos-20261208T020000Z.sql.age", latest_at: "2026-12-08T02:00:30Z" },
    alerts: ["Backups: staging receipt last received 2 h ago (expected every 15 min)", "1 correction not recorded after 1 hour (awaiting off-server receipt)"],
  };

  it("shows the mode, the receipt, the ledger, waiting corrections and the alerts", async () => {
    stubFetch([
      { method: "GET", path: "/api/v1/auth/session", status: 200, body: ADMIN },
      { method: "GET", path: "/api/v1/admin/system", status: 200, body: STATUS },
      {
        method: "GET",
        path: "/api/v1/notices",
        status: 200,
        body: STATUS.alerts.map((a) => ({ kind: "system_alert", text: a, link: "/admin/system", unit_id: null, detail: null, due: null, overdue: true, count: null })),
      },
    ]);
    renderAt("/admin/system");
    expect(await screen.findByRole("heading", { level: 1, name: "System status" })).toBeInTheDocument();
    expect(await screen.findByText(/the staging server pulls the purge ledger about every 15 minutes/)).toBeInTheDocument();
    expect(screen.getByText(/covers ledger record 4/)).toBeInTheDocument();
    expect(screen.getAllByText("Backups: staging receipt last received 2 h ago (expected every 15 min)").length).toBeGreaterThan(0);
    const table = screen.getByRole("table", { name: "Sections held while their correction is recorded" });
    expect(within(table).getByRole("link", { name: "CSC 330-01" })).toHaveAttribute("href", "/assessments/81");
    expect(within(table).getByText(/Overdue\./)).toBeInTheDocument();
    // The banner points Administrators to this page.
    expect(screen.getByText("System notice")).toBeInTheDocument();
  });

  it("says plainly when local-only mode applies", async () => {
    stubFetch([
      { method: "GET", path: "/api/v1/auth/session", status: 200, body: ADMIN },
      { method: "GET", path: "/api/v1/admin/system", status: 200, body: { ...STATUS, mode: "local_only", receipt: null, corrections: [], alerts: [] } },
      { method: "GET", path: "/api/v1/tasks", status: 200, body: [] },
    ]);
    renderAt("/admin/system");
    expect(await screen.findByText(/a loss of the server loses all data/)).toBeInTheDocument();
    expect(screen.getByText("Nothing needs attention.")).toBeInTheDocument();
  });
});
