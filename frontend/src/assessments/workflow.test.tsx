import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App, makeQueryClient } from "../App";
import { setCsrfToken } from "../api/client";
import { session, stubFetch, type FakeRoute } from "../test/fetch";

/** I-8: submitting, the Director's review actions, the task list and finalized program
 * reports (UI design §5, §6.8, §8, §11.7). Synthetic data only. */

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

const UNIT = {
  id: 81,
  unit_kind: "section",
  label: "CSC 201-01",
  course_id: 5,
  subject: "CSC",
  course_number: "201",
  course_title: "Data Structures",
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
  correction: { state: null, requested_at: null, recorded_at: null },
};
const STATE = {
  unit_id: 81,
  cycle_no: 1,
  status: "in_progress",
  assignee: null,
  assignee_id: null,
  submitted_by: null,
  submitted_at: null,
  submitted_note: null,
  finalized_by: null,
  finalized_at: null,
  returned: null,
  reopened: null,
  pending_assignment: false,
  fallback: false,
  can_submit: true,
  can_return: false,
  can_finalize: false,
  finalize_note: null,
  can_reopen: false,
  can_reassign: false,
  history: [],
};

function unitRoutes(state: object, unit: object = UNIT, nav = ["home", "assessments"]): FakeRoute[] {
  return [
    { method: "GET", path: "/api/v1/auth/session", status: 200, body: session({ is_instructor: true, navigation: nav }) },
    { method: "GET", path: "/api/v1/units/81", status: 200, body: unit },
    { method: "GET", path: "/api/v1/units/81/evidence", status: 200, body: { instruments: [], declaration: null, withheld: [] } },
    { method: "GET", path: "/api/v1/units/81/mappings", status: 200, body: { clos: [], other_clos: [], instruments: [], coverage: [] } },
    { method: "GET", path: "/api/v1/units/81/checklist", status: 200, body: [] },
    { method: "GET", path: "/api/v1/units/81/workflow", status: 200, body: state },
  ];
}

describe("the instructor submits (AC-27.2; UI design §6.8)", () => {
  it("confirms, sends the note and reports the submission", async () => {
    const calls = stubFetch([...unitRoutes(STATE), { method: "POST", path: "/api/v1/units/81/submit", status: 200, body: { ...STATE, status: "submitted" } }]);
    renderAt("/assessments/81?step=submit");
    const user = userEvent.setup();
    await user.type(await screen.findByRole("textbox", { name: /Note to your Director/ }), "Ready.");
    await user.click(screen.getByRole("button", { name: "Submit for review" }));
    expect(screen.getByRole("alertdialog", { name: "Submit CSC 201-01 for review?" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Submit" }));
    expect(await screen.findByText("CSC 201-01 was submitted for review.")).toBeInTheDocument();
    const post = calls.find((c) => c.method === "POST");
    expect(JSON.parse(post?.body ?? "{}")).toEqual({ note: "Ready." });
  });

  it("shows the Director's comment when the assessment is returned", async () => {
    stubFetch(unitRoutes({ ...STATE, status: "returned", returned: { comment: "Map the quiz.", at: "2025-11-28T10:00:00Z", by: "D. Director" } }, { ...UNIT, status: "returned" }));
    renderAt("/assessments/81");
    expect(await screen.findByText(/Returned for revision on .* by D\. Director\./)).toBeInTheDocument();
    expect(screen.getByText("Map the quiz.")).toBeInTheDocument();
  });
});

describe("the Director reviews (AC-27.2, AC-27.3; UI design §8.2)", () => {
  const submitted = { ...STATE, status: "submitted", submitted_by: "A. Rivera", submitted_at: "2025-11-28T10:00:00Z", can_submit: false };

  it("returns with a required comment", async () => {
    const calls = stubFetch([
      ...unitRoutes({ ...submitted, can_return: true, can_finalize: true }, { ...UNIT, status: "submitted", can_import: false, can_map: false }),
      { method: "POST", path: "/api/v1/units/81/return", status: 200, body: { ...STATE, status: "returned" } },
    ]);
    renderAt("/assessments/81");
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: "Return for revision…" }));
    const send = screen.getByRole("button", { name: "Return" });
    expect(send).toBeDisabled();
    await user.type(screen.getByRole("textbox", { name: /What needs to change/ }), "Map the quiz.");
    await user.click(send);
    expect(await screen.findByText("CSC 201-01 was returned for revision.")).toBeInTheDocument();
    expect(JSON.parse(calls.find((c) => c.method === "POST")?.body ?? "{}")).toEqual({ comment: "Map the quiz." });
  });

  it("explains, instead of offering Finalize, when the Director submitted it", async () => {
    const note = "You submitted this assessment, so another Director of CS or, if none can act, an Administrator must finalize it.";
    stubFetch(unitRoutes({ ...submitted, can_return: true, finalize_note: note }, { ...UNIT, status: "submitted" }));
    renderAt("/assessments/81");
    expect(await screen.findByText(note)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Finalize…" })).not.toBeInTheDocument();
  });

  it("finalizes after confirmation", async () => {
    const calls = stubFetch([
      ...unitRoutes({ ...submitted, can_finalize: true }, { ...UNIT, status: "submitted" }),
      { method: "POST", path: "/api/v1/units/81/finalize", status: 200, body: { ...STATE, status: "finalized" } },
    ]);
    renderAt("/assessments/81");
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: "Finalize…" }));
    await user.click(screen.getByRole("button", { name: "Finalize" }));
    expect(await screen.findByText("CSC 201-01 was finalized. Its results are official.")).toBeInTheDocument();
    expect(calls.some((c) => c.method === "POST" && c.path === "/api/v1/units/81/finalize")).toBe(true);
  });
});

describe("the task list (AC-27.7; UI design §5)", () => {
  it("lists the tasks with their actions and an overdue label in words", async () => {
    stubFetch([
      { method: "GET", path: "/api/v1/auth/session", status: 200, body: session({ is_instructor: true, navigation: ["home", "assessments"] }) },
      { method: "GET", path: "/api/v1/assessments", status: 200, body: [] },
      {
        method: "GET",
        path: "/api/v1/tasks",
        status: 200,
        body: [
          { kind: "returned", text: "CSC 201-02: returned for revision", link: "/assessments/82", unit_id: 82, detail: "Map the lab rubric.", due: "2025-12-15", overdue: true, count: null },
          { kind: "not_started", text: "CSC 201-01: not started", link: "/assessments/81", unit_id: 81, detail: null, due: null, overdue: false, count: null },
        ],
      },
    ]);
    renderAt("/");
    expect(await screen.findByRole("heading", { name: "Your tasks (2)" })).toBeInTheDocument();
    expect(screen.getByText(/Overdue: due/)).toBeInTheDocument();
    expect(screen.getByText("· “Map the lab rubric.”")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Revise" })).toHaveAttribute("href", "/assessments/82");
    expect(screen.getByRole("link", { name: "Start assessment" })).toHaveAttribute("href", "/assessments/81");
  });
});

describe("a finalized program report (AC-28.1, AC-28.2; UI design §11.7)", () => {
  it("shows the snapshot and runs the reproduction check", async () => {
    const report = {
      basis: "official",
      term_id: 9,
      term: "Fall 2025",
      sessions: false,
      methodology_version: "M-1.0",
      limitations: "Results describe assessment observations, not students.",
      program_id: 3,
      program: "CS",
      program_name: "BS Computer Science",
      program_status: "active",
      plos: [],
      contributing_courses: [],
      coverage_map: [],
      units: [],
      unit_counts: [],
      caution: "Not rankings.",
    };
    stubFetch([
      { method: "GET", path: "/api/v1/auth/session", status: 200, body: session({ navigation: ["home", "reports"] }) },
      {
        method: "GET",
        path: "/api/v1/reports/snapshots/12",
        status: 200,
        body: { id: 12, program_id: 3, period_id: 4, period: "Fall 2025", finalized_at: "2025-12-20T15:00:00Z", finalized_by: "D. Director", methodology_version: "M-1.0", units: 38, reissued: false, reissue_note: null, sha256: "ab", definitions_differ: false, report },
      },
      { method: "GET", path: "/api/v1/reports/snapshots/12/reproduction", status: 200, body: { snapshot_id: 12, reproduces: true, differences: [] } },
    ]);
    renderAt("/reports/snapshots/12");
    expect(await screen.findByRole("heading", { level: 1, name: "Finalized program report · CS BS Computer Science · Fall 2025" })).toBeInTheDocument();
    expect(screen.getByText(/methodology M-1\.0 · 38 sections/)).toBeInTheDocument();
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Check that it reproduces" }));
    await waitFor(() => expect(screen.getByText("Recalculated from its recorded versions: every result matches exactly.")).toBeInTheDocument());
  });
});
