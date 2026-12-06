import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App, makeQueryClient } from "../App";
import { setCsrfToken } from "../api/client";
import { session, stubFetch, type FakeRoute } from "../test/fetch";
import { readCourseRows } from "./csv";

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
const term = (id: number, code: string, sequence: number, status = "active") => ({
  id,
  parent_term_id: null,
  code,
  name: code,
  term_type: "fall",
  academic_year: "2025-2026",
  start_date: "2025-08-25",
  end_date: "2025-12-12",
  sequence,
  effective_sequence: sequence,
  status,
  submission_deadline: null,
  version: 1,
});
const TERMS: FakeRoute = { method: "GET", path: "/api/v1/terms", status: 200, body: [term(9, "FA2025", 10), term(10, "SP2026", 11, "planned")] };
const PROGRAMS: FakeRoute = {
  method: "GET",
  path: "/api/v1/curriculum/programs",
  status: 200,
  body: [{ id: 3, code: "BSCS", name: "BS Computer Science", owning_unit_name: "Computing", can_manage: true }],
};
const version = (overrides: Record<string, unknown> = {}) => ({
  id: 41,
  version_no: 1,
  effective_from_term_id: 9,
  effective_from_code: "FA2025",
  revision_no: 5,
  change_class: "initial",
  comparable_to_previous: null,
  status: "active",
  code: "PLO 2",
  title: "Design computing solutions",
  description: "Synthetic PLO text.",
  ...overrides,
});
const MAP = {
  courses: [{ id: 5, subject: "CSC", number: "201", title: "Data Structures", owning_unit_id: 1, owning_unit_name: "Computing", requirement: "required", shared: false }, { id: 6, subject: "MAT", number: "210", title: "Discrete", owning_unit_id: 2, owning_unit_name: "Mathematics", requirement: "elective", shared: true }],
  clos: [
    { id: 11, course_id: 5, version_id: 71, code: "CLO 1", description: "Synthetic CLO." },
    { id: 12, course_id: 6, version_id: 72, code: "CLO 3", description: "Synthetic shared CLO." },
  ],
  plos: [{ id: 21, version_id: 41, code: "PLO 2", title: "Design" }],
  mappings: [{ id: 31, clo_id: 12, plo_id: 21, confirmation: "needs_confirmation" }],
  outcome_mappings: [{ plo_id: 21, outcome_id: 1, outcome_code: "SO 2", framework_name: "ABET CAC", framework_version: "2025" }],
  gaps: { unmapped_plos: [], unmapped_clos: [11], plos_without_contributing_courses: [21], plos_with_several_paths: [] },
};

describe("Curriculum area", () => {
  it("is in the header for a Director and lists the programs in scope", async () => {
    stubFetch([signedIn, PROGRAMS]);
    renderAt("/curriculum");
    expect(await screen.findByRole("link", { name: /BS Computer Science/ })).toHaveAttribute("href", "/curriculum/programs/3");
    expect(within(screen.getByRole("navigation", { name: "Main" })).getByRole("link", { name: "Curriculum" })).toBeInTheDocument();
    expect(document.title).toBe("Curriculum — Argos Program Assessment");
  });

  it("classifies a PLO change and sends a revision from a later term (AC-07.2)", async () => {
    const calls = stubFetch([
      signedIn,
      PROGRAMS,
      TERMS,
      { method: "GET", path: "/api/v1/programs/3/plos", status: 200, body: [{ id: 21, replaces_id: null, adopted_outcome_id: null, in_effect: version(), versions: [version()] }] },
      { method: "GET", path: "/api/v1/programs/3/map", status: 200, body: MAP },
      { method: "GET", path: "/api/v1/frameworks", status: 200, body: [] },
      { method: "POST", path: "/api/v1/plos/21/changes", status: 201, body: { version_no: 2, flagged_mapping_ids: [] } },
    ]);
    renderAt("/curriculum/programs/3");
    expect(await screen.findByRole("rowheader", { name: "Design computing solutions" })).toBeInTheDocument();
    expect(screen.getByText("ABET CAC SO 2")).toBeInTheDocument();
    const u = userEvent.setup();
    await u.click(screen.getByRole("button", { name: "Change PLO 2" }));
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByText("Results already finalized are not affected.")).toBeInTheDocument();
    await u.click(within(dialog).getByRole("radio", { name: "Revision" }));
    const effective = within(dialog).getByLabelText(/Effective from/);
    // Only terms after the latest version are offered for a revision.
    expect(within(effective).queryByRole("option", { name: "FA2025 (FA2025)" })).toBeNull();
    await u.selectOptions(effective, "10");
    await u.click(within(dialog).getByRole("radio", { name: "No" }));
    await u.clear(within(dialog).getByLabelText(/^Title/));
    await u.type(within(dialog).getByLabelText(/^Title/), "Design and evaluate");
    await u.click(within(dialog).getByRole("button", { name: "Save" }));
    expect(await screen.findByText("PLO 2 was revised.")).toBeInTheDocument();
    const sent = JSON.parse(String(calls.find((c) => c.method === "POST")?.body));
    expect(sent).toMatchObject({ change_class: "revision", effective_from_term_id: 10, comparable_to_previous: false, title: "Design and evaluate" });
  });

  it("shows target sources and checks performance categories before saving (BR-R11, MR-44)", async () => {
    const targets = (source: string, value = "3.5000") => ({ mean_target: { value, source }, observation_threshold: { value: "3.0000", source: "institution" }, percentage_target: { value: "75.0000", source: "institution" } });
    stubFetch([
      signedIn,
      PROGRAMS,
      TERMS,
      { method: "GET", path: "/api/v1/programs/3/plos", status: 200, body: [{ id: 21, replaces_id: null, adopted_outcome_id: null, in_effect: version(), versions: [version()] }] },
      { method: "GET", path: "/api/v1/programs/3/targets", status: 200, body: { program: targets("program", "3.7500"), plos: [{ plo_id: 21, targets: targets("plo", "4.0000") }], history: [] } },
      { method: "GET", path: "/api/v1/programs/3/categories", status: 200, body: { version_no: null, effective_from_code: null, categories: [{ label: "Below", lower_bound: "0" }, { label: "Approaching", lower_bound: "2" }, { label: "Meets", lower_bound: "3" }, { label: "Exceeds", lower_bound: "4" }] } },
    ]);
    renderAt("/curriculum/programs/3?tab=targets");
    const row = await screen.findByRole("row", { name: /PLO 2/ });
    expect(row).toHaveTextContent("4.0000This outcome");
    expect(screen.getByRole("row", { name: /^Program/ })).toHaveTextContent("3.7500Program");
    const u = userEvent.setup();
    await u.click(screen.getByRole("link", { name: "Performance categories" }));
    expect(await screen.findByText("4 to 5.00")).toBeInTheDocument();
    await u.clear(screen.getByLabelText("Category 1 lower bound"));
    await u.type(screen.getByLabelText("Category 1 lower bound"), "1");
    expect(screen.getByText("The lowest category must start at 0.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save categories" })).toBeDisabled();
  });

  it("marks shared CLOs and mappings needing confirmation, lists gaps, and maps from a term (AC-10.1, AC-10.2)", async () => {
    const calls = stubFetch([
      signedIn,
      PROGRAMS,
      TERMS,
      { method: "GET", path: "/api/v1/programs/3/map", status: 200, body: MAP },
      { method: "POST", path: "/api/v1/programs/3/clo-mappings", status: 201, body: { id: 32 } },
    ]);
    renderAt("/curriculum/programs/3/map");
    expect(await screen.findByText("shared, owned by Mathematics")).toBeInTheDocument();
    expect(screen.getByText("needs confirmation")).toBeInTheDocument();
    const gaps = screen.getByRole("region", { name: "Gap analysis" });
    expect(within(gaps).getByText("CSC 201 CLO 1")).toBeInTheDocument();
    const u = userEvent.setup();
    await u.click(screen.getByRole("checkbox", { name: "CSC 201 CLO 1 mapped to PLO 2" }));
    const dialog = await screen.findByRole("dialog", { name: "Map CSC 201 CLO 1 to PLO 2" });
    expect(within(dialog).getByLabelText(/Effective from/)).toHaveValue("9");
    await u.click(within(dialog).getByRole("button", { name: "Save" }));
    await waitFor(() => expect(calls.some((c) => c.method === "POST")).toBe(true));
    expect(JSON.parse(String(calls.find((c) => c.method === "POST")?.body))).toEqual({ clo_id: 11, plo_id: 21, active: true, effective_from_term_id: 9 });
  });

  it("shows a pending course and the owning unit's CLO control (AC-06.5, AC-08.1)", async () => {
    stubFetch([
      signedIn,
      PROGRAMS,
      TERMS,
      {
        method: "GET",
        path: "/api/v1/courses/5",
        status: 200,
        body: {
          id: 5,
          subject: "MAT",
          number: "210",
          title: "Discrete",
          credits: "3.00",
          owning_unit_id: 2,
          owning_unit_name: "Mathematics",
          first_effective_term_id: 9,
          first_term_code: "FA2025",
          status: "active",
          responsible_program_id: null,
          version: 1,
          inclusions: [{ program_id: 3, program_code: "BSCS", program_name: "BS Computer Science", active: true, requirement: "elective", versions: [{ version_no: 1, effective_from_term_id: 9, effective_from_code: "FA2025", active: true, requirement: "elective", revision_no: 4 }] }],
          can_manage: true,
          can_manage_clos: false,
          can_assign_responsible: false,
          manageable_program_ids: [3],
        },
      },
      { method: "GET", path: "/api/v1/courses/5/clos", status: 200, body: [] },
    ]);
    renderAt("/curriculum/courses/5");
    expect(await screen.findByText(/Pending assignment. No one can finalize/)).toBeInTheDocument();
    expect(screen.getByText(/Owned by Mathematics/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Add CLO" })).toBeNull();
    expect(screen.queryByRole("combobox", { name: "Responsible program" })).toBeNull();
  });

  it("confirms a flagged mapping with the old and new text side by side (AC-08.2)", async () => {
    const calls = stubFetch([
      signedIn,
      PROGRAMS,
      {
        method: "GET",
        path: "/api/v1/programs/3/confirmations",
        status: 200,
        body: [{ mapping_id: 31, clo_id: 12, plo_id: 21, plo_code: "PLO 2", course: "MAT 210", owning_unit_name: "Mathematics", effective_from_term_id: 10, effective_from_code: "SP2026", previous: { code: "CLO 3", description: "Old synthetic text." }, revised: { code: "CLO 3", description: "New synthetic text." } }],
      },
      { method: "POST", path: "/api/v1/programs/3/confirmations/31", status: 204 },
    ]);
    renderAt("/curriculum/confirmations");
    expect(await screen.findByText("CLO 3: Old synthetic text.")).toBeInTheDocument();
    expect(screen.getByText("CLO 3: New synthetic text.")).toBeInTheDocument();
    await userEvent.setup().click(screen.getByRole("button", { name: "Confirm mapping" }));
    await waitFor(() => expect(calls.find((c) => c.method === "POST")?.body).toBe(JSON.stringify({ confirm: true })));
  });
});

describe("course import file (AC-11.8)", () => {
  it("reads rows in the browser and flags missing fields and repeats", () => {
    const csv = [
      "subject,number,title,credits,owning_unit,first_term,status,curricula,responsible_program",
      'CSC,410,"Synthetic, Course",3,CMP,FA2025,active,CS:FA2025:required; MATH:FA2025:elective,CS',
      "CSC,411,,3,CMP,FA2025,active,MATH:FA2025:required,",
      "CSC,412,A,3,CMP,FA2025,active,CS:FA2025:sometimes,",
      "CSC,413,B,3,CMP,FA2025,active,CS:FA2025:required,",
      "csc,413,C,3,CMP,FA2025,active,CS:FA2025:required,",
    ].join("\n");
    const { rows, error } = readCourseRows(csv);
    expect(error).toBeNull();
    expect(rows[0]).toMatchObject({ line: 2, title: "Synthetic, Course", responsible_program: "CS", problem: null });
    expect(rows[0]?.curricula).toEqual([
      { program: "CS", term: "FA2025", requirement: "required" },
      { program: "MATH", term: "FA2025", requirement: "elective" },
    ]);
    expect(rows[1]?.problem).toBe("The title is missing.");
    expect(rows[2]?.problem).toMatch(/not PROGRAM:TERM:required or elective/);
    expect(rows[3]?.problem).toBe("CSC 413 repeats in the file.");
    expect(rows[4]?.problem).toBe("CSC 413 repeats in the file.");
    expect(readCourseRows("subject,number\nA,1").error).toMatch(/header is missing/);
  });
});
