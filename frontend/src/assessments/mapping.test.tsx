import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App, makeQueryClient } from "../App";
import { setCsrfToken } from "../api/client";
import { session, stubFetch, type FakeRoute } from "../test/fetch";

/** I-6: the four-step workspace, mapping with the exclusive mode, copying, the checklist and
 * the preliminary preview (UI design §6.2, §6.5 – §6.8). Synthetic data only. */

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

const signedIn: FakeRoute = { method: "GET", path: "/api/v1/auth/session", status: 200, body: session({ is_instructor: true, navigation: ["home", "assessments"] }) };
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
const CLOS = [
  { clo_id: 1, code: "CLO 1", description: "Analyze algorithms." },
  { clo_id: 2, code: "CLO 2", description: "Implement structures." },
];
const component = (id: number, title: string, level: string, clo_ids: number[] = []) => ({
  id,
  key: title,
  title,
  level,
  component_type: level === "total" ? "score" : "question",
  max_score: level === "total" ? "100" : "10",
  clo_ids,
  review_clo_ids: [] as number[],
});
const MAPPINGS = {
  clos: CLOS,
  other_clos: [] as { clo_id: number; code: string; description: string }[],
  instruments: [
    {
      id: 11,
      key: "Midterm",
      name: "Midterm",
      evidence_type: "direct",
      group_graded: false,
      selection_mode: "total",
      version_no: 1,
      components: [component(101, "Total", "total", [1]), component(102, "Q1", "item"), component(103, "Q2", "item")],
    },
  ],
  coverage: [
    { clo_id: 1, mapped: true },
    { clo_id: 2, mapped: false },
  ],
};
const EVIDENCE = { instruments: [], declaration: null, withheld: [] };
const CHECKLIST = [{ code: "clo_unmapped", severity: "warning", step: "mapping", message: "CLO 2 has no evidence in this section." }];

const WORKFLOW = {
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

function routes(extra: FakeRoute[] = []): FakeRoute[] {
  return [
    signedIn,
    { method: "GET", path: "/api/v1/units/81", status: 200, body: UNIT },
    { method: "GET", path: "/api/v1/units/81/evidence", status: 200, body: EVIDENCE },
    { method: "GET", path: "/api/v1/units/81/mappings", status: 200, body: MAPPINGS },
    { method: "GET", path: "/api/v1/units/81/checklist", status: 200, body: CHECKLIST },
    { method: "GET", path: "/api/v1/units/81/workflow", status: 200, body: WORKFLOW },
    ...extra,
  ];
}

describe("the mapping step (US-18, AC-18.1 – AC-18.3)", () => {
  it("shows the four steps with their completeness and maps by checkbox, saved as it changes", async () => {
    const calls = stubFetch(routes([{ method: "PUT", path: "/api/v1/units/81/mappings", status: 200, body: { changed: true, mapped: true } }]));
    renderAt("/assessments/81?step=mapping");
    // Total mode shows only the total row (BR-R03 is structural); the items are hidden.
    const grid = await screen.findByRole("table", { name: "Midterm: components and CLOs" });
    const tabs = screen.getByRole("tablist", { name: "Assessment steps" });
    await waitFor(() => expect(within(tabs).getAllByRole("tab").map((t) => t.textContent)).toEqual(["1 Evidencenothing yet", "2 Mapping1 of 1 mapped", "3 Reviewpreliminary", "4 Submit1 to check"]));
    expect(within(tabs).getByRole("tab", { name: /2 Mapping/ })).toHaveAttribute("aria-selected", "true");
    expect(within(grid).getAllByRole("row")).toHaveLength(2);
    expect(screen.getByText("2 question or criterion rows are hidden in this mode.")).toBeInTheDocument();
    expect(screen.getByRole("checkbox", { name: "Map Total to CLO 1" })).toBeChecked();
    expect(screen.getByText("CLO 2 has no evidence in this section.")).toBeInTheDocument();
    const user = userEvent.setup();
    await user.click(screen.getByRole("checkbox", { name: "Map Total to CLO 2" }));
    expect(await screen.findByText("Saved: Total to CLO 2 mapped.")).toBeInTheDocument();
    const put = calls.find((c) => c.method === "PUT");
    expect(JSON.parse(put?.body ?? "{}")).toEqual({ component_id: 101, clo_id: 2, mapped: true });
  });

  it("asks before a mode change removes mappings, then sends the confirmation (AC-18.2)", async () => {
    const calls = stubFetch(routes([{ method: "PUT", path: "/api/v1/units/81/instruments/11/mode", status: 200, body: { changed: true, selection_mode: "items", removed: 1 } }]));
    renderAt("/assessments/81?step=mapping");
    const user = userEvent.setup();
    await user.click(await screen.findByRole("radio", { name: "Individual questions or criteria" }));
    const dialog = await screen.findByRole("alertdialog", { name: "Switch Midterm to individual questions or criteria?" });
    expect(within(dialog).getByText(/removes its 1 current mapping\. Results will count each question/)).toBeInTheDocument();
    await user.click(within(dialog).getByRole("button", { name: "Cancel" }));
    expect(calls.some((c) => c.method === "PUT")).toBe(false);
    await user.click(screen.getByRole("radio", { name: "Individual questions or criteria" }));
    await user.click(await screen.findByRole("button", { name: "Switch and remove mappings" }));
    await waitFor(() => expect(calls.some((c) => c.method === "PUT")).toBe(true));
    const put = calls.find((c) => c.method === "PUT");
    expect(put?.path).toBe("/api/v1/units/81/instruments/11/mode");
    expect(JSON.parse(put?.body ?? "{}")).toEqual({ selection_mode: "items", confirm: true });
  });

  it("shows a refusal with the mode named (AC-18.1)", async () => {
    stubFetch(
      routes([
        {
          method: "PUT",
          path: "/api/v1/units/81/mappings",
          status: 409,
          body: { status: 409, title: "Conflict", detail: "Midterm is mapped by total score (total mode), so only its total score can be mapped. Change the mapping mode first." },
        },
      ]),
    );
    renderAt("/assessments/81?step=mapping");
    const user = userEvent.setup();
    await user.click(await screen.findByRole("checkbox", { name: "Map Total to CLO 2" }));
    expect(await screen.findByText(/Midterm is mapped by total score \(total mode\)/)).toBeInTheDocument();
  });

  it("shows a mapping to a CLO no longer active so it can be removed, and keeps each flagged mapping on its own (REV-036)", async () => {
    const flagged = {
      ...MAPPINGS,
      other_clos: [{ clo_id: 9, code: "CLO 9", description: "Discontinued." }],
      instruments: [{ ...MAPPINGS.instruments[0], components: [{ ...component(101, "Total", "total", [1, 2, 9]), review_clo_ids: [1, 2] }, component(102, "Q1", "item")] }],
    };
    const calls = stubFetch([
      ...routes().filter((r) => r.path !== "/api/v1/units/81/mappings"),
      { method: "GET", path: "/api/v1/units/81/mappings", status: 200, body: flagged },
      { method: "POST", path: "/api/v1/units/81/mappings/review", status: 200, body: { changed: true, mapped: true } },
      { method: "PUT", path: "/api/v1/units/81/mappings", status: 200, body: { changed: true, mapped: false } },
    ]);
    renderAt("/assessments/81?step=mapping");
    const grid = await screen.findByRole("table", { name: "Midterm: components and CLOs" });
    expect(within(grid).getByRole("columnheader", { name: "CLO 9 (not active this term)" })).toBeInTheDocument();
    const stale = within(grid).getByRole("checkbox", { name: "Map Total to CLO 9" });
    expect(stale).toBeChecked();
    expect(stale).toBeEnabled();
    const user = userEvent.setup();
    await user.click(within(grid).getByRole("button", { name: "Keep Total mapped to CLO 2" }));
    await waitFor(() => expect(calls.some((c) => c.method === "POST")).toBe(true));
    expect(JSON.parse(calls.find((c) => c.method === "POST")?.body ?? "{}")).toEqual({ component_id: 101, clo_id: 2 });
    await user.click(stale);
    await waitFor(() => expect(calls.some((c) => c.method === "PUT")).toBe(true));
    expect(JSON.parse(calls.find((c) => c.method === "PUT")?.body ?? "{}")).toEqual({ component_id: 101, clo_id: 9, mapped: false });
  });

  it("previews a copy, listing what is unmatched, before applying it (AC-19.1)", async () => {
    const proposal = {
      applied: false,
      source_mappings: 3,
      added: 1,
      instruments: [
        { name: "Midterm", matched: true, selection_mode: "total", mode_change: false, add: [{ component: "Total", clo_code: "CLO 2" }], already: 1, unmatched: [], conflicts: [] },
        { name: "Lab 4", matched: false, selection_mode: "total", mode_change: false, add: [], already: 0, unmatched: ["Total"], conflicts: [] },
      ],
    };
    const calls = stubFetch(
      routes([
        { method: "GET", path: "/api/v1/units/81/mappings/sources", status: 200, body: [{ unit_id: 82, label: "CSC 201-02", mappings: 3 }] },
        { method: "POST", path: "/api/v1/units/81/mappings/copy", status: 200, body: () => ({ ...proposal, applied: calls.filter((c) => c.method === "POST").length > 1 }) },
      ]),
    );
    renderAt("/assessments/81?step=mapping");
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: "Copy mappings from another section…" }));
    const dialog = await screen.findByRole("dialog", { name: "Copy mappings from another section" });
    await user.click(await within(dialog).findByRole("radio", { name: "CSC 201-02 (3 mappings)" }));
    await user.click(within(dialog).getByRole("button", { name: "Show what will be copied" }));
    expect(await within(dialog).findByText("1 mapping will be added. Your existing mappings are kept.")).toBeInTheDocument();
    expect(within(dialog).getByText(/Not found here: Total/)).toBeInTheDocument();
    await user.click(within(dialog).getByRole("button", { name: "Copy 1 mapping" }));
    expect(await within(dialog).findByText("1 mapping was copied. Your existing mappings were kept.")).toBeInTheDocument();
    const bodies = calls.filter((c) => c.method === "POST").map((c) => JSON.parse(c.body ?? "{}") as unknown);
    expect(bodies).toEqual([
      { source_unit_id: 82, apply: false },
      { source_unit_id: 82, apply: true },
    ]);
  });
});

describe("review and submit (AC-20.1; UI design §6.6 – §6.8)", () => {
  it("shows preliminary CLO results with contribution by instrument, and an unassessed CLO as such", async () => {
    const preview = {
      preliminary: true,
      unit_id: 81,
      label: "CSC 201-01",
      clos: [
        {
          ...CLOS[0],
          status: "calculated",
          attainment: "147/40",
          attainment_display: "3.68",
          n: 20,
          datasets: 2,
          low_n: false,
          statistics: { median: "3.50", q1: "3.00", q3: "4.50", sd: "0.92", minimum: "2.50", maximum: "5.00" },
          targets: { mean_target: "3.50", mean_met: true, observation_threshold: "3.00", at_or_above_share: "75.00%", percentage_target: "75.00", percentage_met: true },
          categories: [],
          distribution: [
            { value: "2.50", count: 5 },
            { value: "5.00", count: 15 },
          ],
          contribution: [
            { instrument: "Midterm", selection_mode: "total", components: 1, n: 10, share: "50.00%", warning: false, group_graded: false },
            { instrument: "Quiz", selection_mode: "items", components: 1, n: 10, share: "50.00%", warning: false, group_graded: false },
          ],
          methodology_version: "M-1.0",
        },
        { ...CLOS[1], status: "not_assessed", attainment: null, attainment_display: null, n: 0, datasets: 0, low_n: false, statistics: null, targets: null, categories: [], distribution: [], contribution: [], methodology_version: "M-1.0" },
      ],
    };
    stubFetch(routes([{ method: "GET", path: "/api/v1/units/81/preview", status: 200, body: preview }]));
    renderAt("/assessments/81?step=review");
    expect(await screen.findByText("Preliminary: these results are not official until the assessment is finalized.")).toBeInTheDocument();
    expect(await screen.findByText("Preliminary attainment 3.68 of 5")).toBeInTheDocument();
    const table = screen.getByRole("table", { name: "CLO 1: preliminary contribution by instrument" });
    expect(within(table).getByRole("row", { name: /Quiz Questions or criteria 1 10 50.00%/ })).toBeInTheDocument();
    expect(screen.getByText("Not assessed: no evidence mapped.")).toBeInTheDocument();
  });

  it("collects the checklist on the submit step and links each item to its step", async () => {
    stubFetch(routes());
    renderAt("/assessments/81?step=submit");
    expect(await screen.findByText("Nothing blocks submission. 1 warning.")).toBeInTheDocument();
    expect(await screen.findByRole("button", { name: "Submit for review" })).toBeEnabled();
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Go to mapping" }));
    expect(await screen.findByRole("heading", { name: "2 Mapping" })).toBeInTheDocument();
  });
});
