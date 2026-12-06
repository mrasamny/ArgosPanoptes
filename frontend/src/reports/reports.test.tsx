import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App, makeQueryClient } from "../App";
import { setCsrfToken } from "../api/client";
import { session, stubFetch, type FakeRoute } from "../test/fetch";

/** I-7: the report filter bar, result cards with their charts and tables, and the rendering
 * of filtered models (UI design §11). Synthetic data only. */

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

const signedIn: FakeRoute = { method: "GET", path: "/api/v1/auth/session", status: 200, body: session({ navigation: ["home", "reports"] }) };
const TERMS = [
  { id: 9, code: "FA25", name: "Fall 2025", term_type: "fall", academic_year: "2025-2026", start_date: "2025-08-25", end_date: "2025-12-12", sequence: 10, effective_sequence: 10, status: "active", version: 1, parent_term_id: null },
  { id: 10, code: "FA25-1", name: "Fall I", term_type: "session", academic_year: "2025-2026", start_date: "2025-08-25", end_date: "2025-10-12", sequence: null, effective_sequence: 10, status: "active", version: 1, parent_term_id: 9 },
];
const CONFIG = {
  methodology_version: "M-1.0",
  mean_target: "3.75",
  observation_threshold: "3.00",
  percentage_target: "75.00",
  diagnostic_difference_threshold: "0.50",
  low_n_threshold: 10,
  instrument_share_threshold: "50.00",
  course_share_threshold: "60.00",
  categories: [],
};
const empty = { statistics: null, targets: null, categories: [], distribution: [], coverage: null, diagnostic: null, contribution: null, configuration: CONFIG, evidence_version_ids: null };
const PLO2 = {
  ...empty,
  status: "calculated",
  attainment: "103/28",
  attainment_display: "3.68",
  n: 56,
  datasets: 3,
  low_n: false,
  small_population: false,
  statistics: { median: "4.00", q1: "3.00", q3: "4.00", sd: "0.60", minimum: "2.50", maximum: "4.00" },
  targets: { mean_target: "3.75", mean_met: false, observation_threshold: "3.00", at_or_above_share: "92.86%", percentage_target: "75.00", percentage_met: true },
  distribution: [
    { value: "2.50", count: 4 },
    { value: "3.00", count: 12 },
    { value: "4.00", count: 40 },
  ],
  coverage: { assessed: 3, mapped: 4, expected_assessed: null, expected: null },
  diagnostic: { value: "19/6", value_display: "3.17", difference_display: "0.51", flagged: true, difference_threshold: "0.50", low_n_threshold: 10, clos: [{ clo_id: 1, clo: "CSC 201 CLO 1", n: 40, attainment_display: "4.00", low_n: false }] },
  contribution: {
    instruments: [],
    courses: [
      { course_id: 1, course: "CSC 201", n: 40, share: "71.43%", warning: true },
      { course_id: 2, course: "CSC 310", n: null, share: null, warning: false, suppressed: "Suppressed to protect a small group" },
      { course_id: 3, course: "CSC 320", n: null, share: null, warning: false, suppressed: "Suppressed (fewer than 5 observations)" },
    ],
    course_lines: [{ course_id: 1, course: "CSC 201", summary: "Instruments in CSC 201 (detail not available at your access level)", n: 40, share: "71.43%", group_graded: false }],
    instrument_warning_unattributed: true,
    clos: ["CSC 201 CLO 1"],
    dichotomous_share: "0.00%",
    instrument_threshold: "50.00",
    course_threshold: "60.00",
  },
};
const PROGRAM = {
  basis: "official",
  term_id: 9,
  term: "Fall 2025",
  sessions: false,
  methodology_version: "M-1.0",
  limitations: "Results describe assessment observations, not students.",
  program_id: 4,
  program: "CS",
  program_name: "Computer Science",
  plos: [
    {
      plo_id: 7,
      code: "PLO 2",
      title: "Design computing solutions",
      outcome_codes: ["SO 2"],
      card: PLO2,
      sections: 3,
      withheld_sections: 1,
      trace: [
        { clo_id: 3, code: "CLO 1", course_id: 3, course: "CSC 320", shared_with: [], restricted: true, sections: [], status: "suppressed", suppressed: "Suppressed (fewer than 5 observations)", attainment: null, attainment_display: null, n: null, small_population: false },
      ],
    },
    { plo_id: 8, code: "PLO 3", title: "Communicate", outcome_codes: [], card: { ...empty, status: "not_assessed", attainment: null, attainment_display: null, n: 0, datasets: 0, low_n: false, small_population: false }, sections: 0, withheld_sections: 0, trace: [] },
  ],
  contributing_courses: [{ course_id: 1, course: "CSC 201", shared_with: ["MATH"] }],
  coverage_map: [{ plo_id: 7, clo_id: 3, clo: "CSC 320 CLO 1", course_id: 3, addressed: true, evidence_collected: true, expected: false }],
  units: [],
  unit_counts: [{ course_id: 1, evidence: 1, withheld: 1, never_imported: 0 }],
  caution: "Results from different programs use different mappings and evidence; they are not rankings.",
};

function routes(extra: FakeRoute[] = []): FakeRoute[] {
  return [
    signedIn,
    { method: "GET", path: "/api/v1/terms", status: 200, body: TERMS },
    { method: "GET", path: "/api/v1/reports/scope", status: 200, body: { programs: [{ id: 4, label: "CS — Computer Science" }], courses: [], units: [] } },
    ...extra,
  ];
}

describe("reports (UI design §11; AC-29.1 – AC-29.3, AC-30.1, AC-31.1)", () => {
  it("offers only terms (not sessions) and the programs in scope, and keeps the filters in the address", async () => {
    const calls = stubFetch(routes([{ method: "GET", path: "/api/v1/reports/programs/4", status: 200, body: PROGRAM }]));
    renderAt("/reports");
    expect(await screen.findByText("Choose a term to see reports.")).toBeInTheDocument();
    const user = userEvent.setup();
    const term = await screen.findByLabelText("Term");
    expect(within(term).queryByRole("option", { name: "Fall I" })).toBeNull();
    await user.selectOptions(term, "9");
    await user.selectOptions(await screen.findByLabelText("Program"), "4");
    expect(await screen.findByRole("heading", { name: /Program report · CS Computer Science · Fall 2025 · OFFICIAL/ })).toBeInTheDocument();
    const report = calls.find((c) => c.path === "/api/v1/reports/programs/4");
    expect(report).toBeDefined();
  });

  it("renders a filtered PLO card: target words, suppression labels, unattributed indicator, and tables for every chart", async () => {
    stubFetch(routes([{ method: "GET", path: "/api/v1/reports/programs/4", status: 200, body: PROGRAM }]));
    renderAt("/reports?term=9&program=4");
    const card = (await screen.findByRole("heading", { name: /PLO 2 Design computing solutions/ })).closest("article") as HTMLElement;
    expect(within(card).getByText("OFFICIAL · Fall 2025")).toBeInTheDocument();
    expect(within(card).getByText("3.68 of 5")).toBeInTheDocument();
    expect(within(card).getByText("Mean target 3.75: ✗ below target")).toBeInTheDocument();
    expect(within(card).getByText(/56 observations · 3 datasets · 3 sections · 1 section withheld \(fewer than 5 students\)/)).toBeInTheDocument();
    expect(within(card).getByText("Coverage: 3 of 4 mapped CLOs assessed")).toBeInTheDocument();
    expect(within(card).getByText(/Diagnostic \(equal-weighted CLOs\): 3.17/)).toBeInTheDocument();
    expect(within(card).getByText("⚑ An instrument contributes ≥ 50.00% of observations")).toBeInTheDocument();
    expect(within(card).getByText(/framework outcomes SO 2/)).toBeInTheDocument();
    const courses = within(card).getByRole("table", { name: /Contributions by course/ });
    expect(within(courses).getByRole("row", { name: /CSC 320 Suppressed \(fewer than 5 observations\)/ })).toBeInTheDocument();
    expect(within(courses).getByRole("row", { name: /CSC 310 Suppressed to protect a small group/ })).toBeInTheDocument();
    expect(within(card).getByRole("table", { name: /^Distribution: Fall 2025/ })).toBeInTheDocument();
    expect(within(card).getByRole("table", { name: /^Actual versus target/ })).toBeInTheDocument();
    expect(within(card).getByRole("table", { name: /^Official versus diagnostic/ })).toBeInTheDocument();
    // A PLO without evidence is "not assessed", never 0 (AC-21.1).
    const other = (await screen.findByRole("heading", { name: /PLO 3 Communicate/ })).closest("article") as HTMLElement;
    expect(within(other).getByText("Not assessed: no evidence mapped for this term")).toBeInTheDocument();
    expect(screen.getByText(/Summary: 2 PLOs · 0 meet the mean target · 1 below · 1 without a result/)).toBeInTheDocument();
    expect(screen.getByText(PROGRAM.caution)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Statistical limitations" })).toBeInTheDocument();
  });

  it("filters by PLO and labels preliminary results (AC-29.1, AC-29.2)", async () => {
    stubFetch(routes([{ method: "GET", path: "/api/v1/reports/programs/4", status: 200, body: { ...PROGRAM, basis: "preliminary" } }]));
    renderAt("/reports?term=9&program=4&basis=preliminary");
    expect(await screen.findByText("Preliminary: includes evidence not yet finalized. These results are not official.")).toBeInTheDocument();
    const user = userEvent.setup();
    await user.selectOptions(screen.getByLabelText("PLO"), "8");
    expect(screen.queryByRole("heading", { name: /PLO 2 Design/ })).toBeNull();
    expect(screen.getByRole("heading", { name: /PLO 3 Communicate/ })).toBeInTheDocument();
  });
});
