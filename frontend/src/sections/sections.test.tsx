import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App, makeQueryClient } from "../App";
import { setCsrfToken } from "../api/client";
import { session, stubFetch, type FakeRoute } from "../test/fetch";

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

const DIRECTOR = session({
  roles: [{ role: "director", access: "manage", scope_type: "program", program_id: 3 }],
  navigation: ["home", "assessments", "reports", "curriculum", "sections"],
});
const signedIn: FakeRoute = { method: "GET", path: "/api/v1/auth/session", status: 200, body: DIRECTOR };
const TERMS: FakeRoute = {
  method: "GET",
  path: "/api/v1/terms",
  status: 200,
  body: [{ id: 9, parent_term_id: null, code: "FA2025", name: "Fall 2025", term_type: "fall", academic_year: "2025-2026", start_date: "2025-08-25", end_date: "2025-12-12", sequence: 10, effective_sequence: 10, status: "active", submission_deadline: null, version: 1 }],
};
const section = (overrides: Record<string, unknown> = {}) => ({
  id: 51,
  course_id: 5,
  subject: "CSC",
  course_number: "201",
  course_title: "Data Structures",
  pending_assignment: false,
  term_id: 9,
  term_code: "FA2025",
  section_number: "01",
  crn: "41023",
  canvas_section_id: null,
  section_group_id: null,
  group_label: null,
  reporting_unit_id: 81,
  status: "not_started",
  status_reason: null,
  instructors: [{ id: 7, display_name: "A. Rivera", username: "arivera" }],
  version: 2,
  can_manage: true,
  can_view_evidence: false,
  ...overrides,
});

describe("Sections area", () => {
  it("lists the term's sections, keeps '01', flags a section without an instructor, and filters", async () => {
    stubFetch([
      signedIn,
      TERMS,
      { method: "GET", path: "/api/v1/sections", status: 200, body: [section(), section({ id: 52, section_number: "80", crn: null, instructors: [], pending_assignment: true })] },
    ]);
    renderAt("/sections");
    expect(await screen.findByRole("link", { name: "CSC 201-01" })).toHaveAttribute("href", "/sections/51");
    expect(within(screen.getByRole("navigation", { name: "Main" })).getByRole("link", { name: "Sections" })).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "No instructor" })).toBeInTheDocument();
    expect(screen.getByText("Course pending assignment")).toBeInTheDocument();
    await userEvent.setup().selectOptions(screen.getByLabelText("Instructor"), "none");
    expect(screen.queryByRole("link", { name: "CSC 201-01" })).toBeNull();
    expect(screen.getByRole("link", { name: "CSC 201-80" })).toBeInTheDocument();
  });

  it("creates an instructor account from the assign dialog and shows its password once (AC-01.2)", async () => {
    const calls = stubFetch([
      signedIn,
      { method: "GET", path: "/api/v1/sections/51", status: 200, body: section() },
      { method: "GET", path: "/api/v1/sections/51/versions", status: 200, body: { clos: [], mappings: [] } },
      { method: "GET", path: "/api/v1/instructors", status: 200, body: [] },
      { method: "POST", path: "/api/v1/instructors", status: 201, body: { id: 90, username: "bosei", one_time_password: "Synthetic-one-time-pass" } },
    ]);
    renderAt("/sections/51");
    const u = userEvent.setup();
    await u.click(await screen.findByRole("button", { name: "Assign instructor" }));
    const dialog = await screen.findByRole("dialog");
    await u.type(within(dialog).getByLabelText(/Search by name/), "osei");
    expect(await within(dialog).findByText("No active account matches.")).toBeInTheDocument();
    await u.click(within(dialog).getByRole("button", { name: "Create instructor account" }));
    // The reduced form: no role, scope or sign-in controls.
    expect(within(dialog).queryByLabelText(/Role/)).toBeNull();
    await u.type(within(dialog).getByLabelText(/Display name/), "B. Osei");
    await u.type(within(dialog).getByLabelText(/^Username/), "bosei");
    await u.click(within(dialog).getByRole("button", { name: "Create and assign" }));
    expect(await screen.findByText("Synthetic-one-time-pass")).toBeInTheDocument();
    expect(JSON.parse(String(calls.find((c) => c.method === "POST")?.body))).toEqual({ display_name: "B. Osei", username: "bosei", email: null, section_ids: [51] });
  });

  it("needs a reason to mark an assessment not required (AC-11.4) and shows bound versions (AC-11.6)", async () => {
    const calls = stubFetch([
      signedIn,
      { method: "GET", path: "/api/v1/sections/51", status: 200, body: section() },
      {
        method: "GET",
        path: "/api/v1/sections/51/versions",
        status: 200,
        body: { clos: [{ clo_id: 11, version_id: 71, version_no: 2, code: "CLO 1", description: "Synthetic CLO.", effective_from_code: "SP2026" }], mappings: [{ clo_id: 11, plo_id: 21, program_code: "BSCS", plo_code: "PLO 2", version_no: 1, confirmation: "confirmed" }] },
      },
      { method: "POST", path: "/api/v1/sections/51/required", status: 200, body: { status: "not_required" } },
    ]);
    renderAt("/sections/51");
    expect(await screen.findByRole("rowheader", { name: "CLO 1: Synthetic CLO." })).toBeInTheDocument();
    expect(screen.getByText("BSCS PLO 2")).toBeInTheDocument();
    const u = userEvent.setup();
    await u.click(screen.getByRole("button", { name: "Mark assessment not required" }));
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByRole("button", { name: "Mark not required" })).toBeDisabled();
    await u.type(within(dialog).getByLabelText(/Reason/), "Independent study.");
    await u.click(within(dialog).getByRole("button", { name: "Mark not required" }));
    await waitFor(() => expect(calls.some((c) => c.method === "POST")).toBe(true));
    expect(JSON.parse(String(calls.find((c) => c.method === "POST")?.body))).toEqual({ required: false, reason: "Independent study." });
  });

  it("counts required units by status and names those pending assignment (AC-11.5)", async () => {
    stubFetch([
      signedIn,
      TERMS,
      { method: "GET", path: "/api/v1/sections", status: 200, body: [] },
      {
        method: "GET",
        path: "/api/v1/sections/progress",
        status: 200,
        body: [
          { reporting_unit_id: 81, unit_kind: "section", course_id: 5, subject: "CSC", course_number: "201", pending_assignment: false, label: "01", section_id: 51, section_group_id: null, status: "finalized" },
          { reporting_unit_id: 82, unit_kind: "section", course_id: 6, subject: "CSC", course_number: "412", pending_assignment: true, label: "01", section_id: 53, section_group_id: null, status: "submitted" },
          { reporting_unit_id: 83, unit_kind: "section", course_id: 5, subject: "CSC", course_number: "201", pending_assignment: false, label: "80", section_id: 52, section_group_id: null, status: "not_required" },
        ],
      },
    ]);
    renderAt("/sections?tab=progress");
    expect(await screen.findByRole("heading", { name: "Not yet finalized (1)" })).toBeInTheDocument();
    expect(screen.getByText(/course pending assignment: no one can finalize it/)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Not required (1)" })).toBeInTheDocument();
    expect(screen.getByText("CSC 201-80")).toBeInTheDocument();
  });
});
