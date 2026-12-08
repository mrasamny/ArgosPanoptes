import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App, makeQueryClient } from "../App";
import { setCsrfToken } from "../api/client";
import { session, stubFetch, type FakeRoute } from "../test/fetch";
import { formatDecimal, parseDecimal } from "./decimal";
import { buildPayload, declaration } from "./evidence";
import { parseStandardCsv, readFile, templateCsv } from "./standardCsv";

const SEED = "7.3141"; // a distinctive synthetic score (AC-13.12)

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
const signedIn: FakeRoute = { method: "GET", path: "/api/v1/auth/session", status: 200, body: INSTRUCTOR };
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
  status: "not_started",
  instructors: [{ id: 7, display_name: "A. Rivera", username: "arivera" }],
  can_import: true,
  correction: { state: null, requested_at: null, recorded_at: null },
};
const EMPTY = { instruments: [], declaration: null, withheld: [] };

const csv = (rows: string[]) =>
  ["instrument,instrument_type,evidence_type,group_graded,assessment_date,component,level,component_type,max_score,min_score,score,count,exclusion", ...rows].join("\n");

function file(text: string | Uint8Array<ArrayBuffer>, name = "scores.csv") {
  return new File([text], name, { type: "text/csv" });
}

describe("exact decimals and the payload (AC-13.3, AC-17.5)", () => {
  it("keeps scores exact and canonical", () => {
    expect(formatDecimal(parseDecimal("7.50") ?? 0n)).toBe("7.5");
    expect(formatDecimal(parseDecimal("-0") ?? 1n)).toBe("0");
    expect(formatDecimal(parseDecimal("0.000001") ?? 0n)).toBe("0.000001");
    expect(parseDecimal("1e3")).toBeNull();
    expect(parseDecimal("7,5")).toBeNull();
    expect(parseDecimal("123456789")).toBeNull();
  });

  it("sends frequencies sorted by value, never in the order entered, with caps and floors", () => {
    const { instruments } = parseStandardCsv(csv(["Exam,exam,direct,no,,Total,total,score,10,,11,,", "Exam,,,,,Total,,,,,-1,,", "Exam,,,,,Total,,,,,7,2,", "Exam,,,,,Total,,,,,7.0,,", "Exam,,,,,Total,,,,,3,,"]));
    const p = buildPayload(instruments, 10, "standard_csv");
    const c = p.instruments[0]?.components[0];
    expect(c?.frequencies).toEqual([
      { score: "-1", count: 1 },
      { score: "3", count: 1 },
      { score: "7", count: 3 },
      { score: "11", count: 1 },
    ]);
    expect([c?.capped_count, c?.floored_count]).toEqual([1, 1]);
    expect(JSON.stringify(p)).not.toMatch(/line|row|student/i);
  });

  it("applies the declaration rules of AC-14.3, AC-14.4 and AC-14.7", () => {
    const comps = Array.from({ length: 8 }, (_, i) => `Final,exam,direct,no,,Q${i + 1},item,question,10,,8,${i === 7 ? 2 : 4},`);
    const { instruments } = parseStandardCsv(csv(comps));
    expect(declaration("", instruments)).toEqual({ state: "missing" });
    expect(declaration("3", instruments)).toEqual({ state: "inconsistent", n: 4, title: "Q1" });
    expect(declaration("4", instruments)).toEqual({ state: "withheld", count: 4 });
    expect(declaration("6", instruments)).toEqual({ state: "accepted", count: 6 });
    expect(declaration("six", instruments)).toEqual({ state: "invalid" });
  });
});

describe("the standardized CSV (AC-14.1, AC-13.6)", () => {
  it("reads its own template", () => {
    const { instruments, errors } = parseStandardCsv(templateCsv());
    expect(errors).toEqual([]);
    expect(instruments.map((i) => [i.name, i.components.length])).toEqual([
      ["Midterm exam", 2],
      ["Lab report", 1],
    ]);
    const lab = instruments[1]?.components[0];
    expect([lab?.componentType, lab?.min, lab?.exclusions.get("missing")]).toEqual(["rubric_total", "1", 2]);
  });

  it("refuses spreadsheets, macro-enabled, oversized, binary and malformed files with nothing parsed", async () => {
    expect(await readFile(file("a,b", "scores.xlsm"))).toEqual({ error: expect.stringContaining("macro-enabled") });
    expect(await readFile(file(new Uint8Array([0x50, 0x4b, 3, 4, 0]), "scores.csv"))).toEqual({ error: expect.stringContaining("spreadsheet or archive") });
    expect(await readFile(file(new Uint8Array([0xd0, 0xcf, 0x11, 0xe0]), "scores.csv"))).toEqual({ error: expect.stringContaining("spreadsheet or archive") });
    expect(await readFile(file(new Uint8Array([0x61, 0, 0x62]), "scores.csv"))).toEqual({ error: "This is not a text CSV file." });
    expect(await readFile(file(new Uint8Array([0xff, 0xfe, 0x41]), "scores.csv"))).toEqual({ error: expect.stringContaining("UTF-8") });
    expect(await readFile(file("x".repeat(2 * 1024 * 1024 + 1)))).toEqual({ error: "The file is larger than 2 MB." });
    expect(await readFile(file("a", "notes.docx"))).toEqual({ error: "Choose a .csv file made from the template." });
    expect(parseStandardCsv('instrument,"broken\n').errors[0]).toMatch(/not closed/);
    expect(parseStandardCsv("instrument,score\nExam,4").errors[0]).toMatch(/header is missing/);
    const extra = parseStandardCsv(csv(["Exam,exam,direct,no,,Total,total,score,10,,8,,"]).replace("exclusion", "exclusion,student_id"));
    expect(extra.errors[0]).toMatch(/columns the template does not/);
  });

  it("reports each problem with its line, never quoting a score", () => {
    const { errors } = parseStandardCsv(csv(["Exam,exam,direct,no,,Total,total,score,10,,A+,,", "Exam,,,,,Total,,,,,5,0,", "Exam,,,,,Total,,,,,5,,late", "Quiz,exam,direct,no,,Total,total,score,0,,1,,"]));
    expect(errors).toEqual([
      expect.stringMatching(/^Line 2: the score is not a number/),
      "Line 3: count must be a whole number of at least 1.",
      "Line 4: give a score or an exclusion, not both.",
      expect.stringMatching(/^Quiz: Total: max_score is required/),
    ]);
    expect(errors.join(" ")).not.toContain("A+");
  });

  it("gives the same payload as manual entry, apart from the source (AC-13.10)", async () => {
    const fromCsv = parseStandardCsv(csv(["Oral presentation,project,direct,no,,Overall score,total,score,4,1,4,6,", "Oral presentation,,,,,Overall score,,,,,3,9,", "Oral presentation,,,,,Overall score,,,,,2,3,", "Oral presentation,,,,,Overall score,,,,,,1,excused"])).instruments;
    const calls = stubFetch([
      signedIn,
      { method: "GET", path: "/api/v1/units/81", status: 200, body: UNIT },
      { method: "GET", path: "/api/v1/units/81/evidence", status: 200, body: EMPTY },
      { method: "POST", path: "/api/v1/units/81/evidence/preview", status: 200, body: { eligible_count: 20, instruments: [{ key: "Oral presentation", name: "Oral presentation", classification: "new", groups: [], added: [], removed: [], reclassified: [], rescaled: [], rescored: [], instrument_changed: false, needs_choice: false, components: [] }] } },
    ]);
    renderAt("/assessments/81");
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: "Enter scores by hand" }));
    await user.type(screen.getByLabelText(/^Instrument/), "Oral presentation");
    await user.selectOptions(screen.getByLabelText("Type"), "project");
    await user.type(screen.getByLabelText(/^Name/), "Overall score");
    await user.type(screen.getByLabelText(/^Maximum/), "4");
    await user.type(screen.getByLabelText(/^Minimum/), "1");
    for (const [i, [s, c]] of [["2", "3"], ["4", "6"], ["3", "9"]].entries()) {
      if (i > 0) await user.click(screen.getByRole("button", { name: "Add a score row" }));
      await user.type(screen.getByLabelText(`Score ${i + 1}`), s ?? "");
      await user.type(screen.getByLabelText(`Count ${i + 1}`), c ?? "");
    }
    await user.click(screen.getByText("Observations not scored (optional)"));
    await user.type(screen.getByLabelText("Excused"), "1");
    await user.click(screen.getByRole("button", { name: "Continue" }));
    await user.type(await screen.findByLabelText(/^Eligible students/), "20");
    await user.click(screen.getByRole("button", { name: "Preview" }));
    await screen.findByText("Preview (not yet saved)");
    const sent = JSON.parse(calls.find((c) => c.path.endsWith("/preview"))?.body ?? "{}") as ReturnType<typeof buildPayload>;
    expect({ ...sent, file_format: "standard_csv" }).toEqual(buildPayload(fromCsv, 20, "standard_csv"));
  });
});

describe("the evidence step of the workspace", () => {
  const SEEDED = csv([`Seeded quiz,quiz,direct,no,,Total,total,score,10,,${SEED},3,`, "Seeded quiz,,,,,Total,,,,,9,1,"]);

  it("withholds below 5 without showing any number, and sends only the instrument names (AC-13.4, AC-15.1)", async () => {
    const calls = stubFetch([
      signedIn,
      { method: "GET", path: "/api/v1/units/81", status: 200, body: UNIT },
      { method: "GET", path: "/api/v1/units/81/evidence", status: 200, body: EMPTY },
      { method: "POST", path: "/api/v1/units/81/withheld", status: 201, body: { id: 5 } },
    ]);
    renderAt("/assessments/81");
    const user = userEvent.setup();
    await user.upload(await screen.findByLabelText("Choose a CSV file"), file(SEEDED));
    const count = await screen.findByLabelText(/^Eligible students/);
    expect(screen.getByText(/Instruments in this file: Seeded quiz/)).toBeInTheDocument();
    await user.type(count, "4");
    const review = screen.getByRole("region", { name: /Check and save/ });
    expect(within(review).getByText("Evidence withheld (fewer than 5 students).")).toBeInTheDocument();
    // No N, count, statistic or distribution anywhere on the screen.
    expect(review.textContent).not.toMatch(/\b(3|4 scores|observations)\b/);
    expect(document.body.textContent).not.toContain(SEED);
    await user.click(screen.getByRole("button", { name: "Record and close" }));
    expect(await screen.findByText(/Evidence withheld \(fewer than 5 students\)\. The instruments were recorded/)).toBeInTheDocument();
    // Nothing but the instrument names left the browser, and nothing was kept in storage.
    expect(calls.filter((c) => c.method === "POST").map((c) => [c.path, c.body])).toEqual([["/api/v1/units/81/withheld", JSON.stringify({ instrument_names: ["Seeded quiz"] })]]);
    expect(calls.some((c) => c.body?.includes(SEED))).toBe(false);
    expect(JSON.stringify({ ...localStorage })).not.toContain(SEED);
    expect(JSON.stringify({ ...sessionStorage })).not.toContain(SEED);
    // The review is closed: the working model is released (AC-13.11).
    expect(screen.queryByRole("region", { name: /Check and save/ })).toBeNull();
  });

  it("previews only after an accepted count, asks about a change, and saves the choice (AC-14.7, AC-16.2)", async () => {
    const preview = {
      eligible_count: 12,
      instruments: [
        {
          key: "Seeded quiz",
          name: "Seeded quiz",
          classification: "score_revision",
          groups: ["scores"],
          added: [],
          removed: [],
          reclassified: [],
          rescaled: [],
          rescored: ["Total"],
          instrument_changed: false,
          needs_choice: true,
          components: [{ key: "Total", title: "Total", n: 4, exclusions: [{ reason: "missing", count: 1 }], capped_count: 0, floored_count: 0, distribution: [{ value: "3.66", count: 3 }, { value: "4.50", count: 1 }] }],
        },
      ],
    };
    const calls = stubFetch([
      signedIn,
      { method: "GET", path: "/api/v1/units/81", status: 200, body: { ...UNIT, status: "in_progress" } },
      { method: "GET", path: "/api/v1/units/81/evidence", status: 200, body: EMPTY },
      { method: "POST", path: "/api/v1/units/81/evidence/preview", status: 200, body: preview },
      { method: "POST", path: "/api/v1/units/81/evidence", status: 200, body: { revision_no: 9, instruments: [{ key: "Seeded quiz", name: "Seeded quiz", instrument_id: 3, classification: "score_revision", outcome: "saved", administration_no: 1 }] } },
    ]);
    renderAt("/assessments/81");
    const user = userEvent.setup();
    await user.upload(await screen.findByLabelText("Choose a CSV file"), file(SEEDED));
    await user.type(await screen.findByLabelText(/^Eligible students/), "3");
    expect(screen.getByText("The count cannot be lower than the 4 scores entered for Total.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Preview" })).toBeNull();
    await user.clear(screen.getByLabelText(/^Eligible students/));
    await user.type(screen.getByLabelText(/^Eligible students/), "12");
    expect(calls.some((c) => c.method === "POST")).toBe(false);
    await user.click(screen.getByRole("button", { name: "Preview" }));
    expect(await screen.findByText("This changes saved evidence.")).toBeInTheDocument();
    expect(screen.getByText("Scores changed: Total")).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: /Replace the saved scores/ })).toBeChecked();
    await user.click(screen.getByRole("radio", { name: /separate administration/ }));
    expect(screen.getByRole("cell", { name: "1 missing" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Save evidence" }));
    expect(await screen.findByText("Evidence saved: Seeded quiz.")).toBeInTheDocument();
    const commit = calls.find((c) => c.method === "POST" && c.path === "/api/v1/units/81/evidence");
    const body = JSON.parse(commit?.body ?? "{}") as ReturnType<typeof buildPayload>;
    expect(body.instruments[0]?.on_change).toBe("new_administration");
    expect(body.eligibility).toEqual({ basis: "declared", count: 12 });
    expect(Object.keys(body).sort()).toEqual(["eligibility", "file_format", "instruments", "schema_version"]);
    await waitFor(() => expect(screen.queryByRole("region", { name: /Check and save/ })).toBeNull());
  });

  it("offers a declared separate administration for an exact match, and sends it only when ticked (I5-002, D-124)", async () => {
    const duplicate = {
      eligible_count: 12,
      instruments: [{ key: "Seeded quiz", name: "Seeded quiz", classification: "duplicate", groups: [], added: [], removed: [], reclassified: [], rescaled: [], rescored: [], instrument_changed: false, needs_choice: false, components: [] }],
    };
    const calls = stubFetch([
      signedIn,
      { method: "GET", path: "/api/v1/units/81", status: 200, body: { ...UNIT, status: "in_progress" } },
      { method: "GET", path: "/api/v1/units/81/evidence", status: 200, body: EMPTY },
      { method: "POST", path: "/api/v1/units/81/evidence/preview", status: 200, body: duplicate },
      { method: "POST", path: "/api/v1/units/81/evidence", status: 200, body: { revision_no: 9, instruments: [{ key: "Seeded quiz", name: "Seeded quiz", instrument_id: 3, classification: "new_administration", outcome: "saved", administration_no: 2 }] } },
    ]);
    renderAt("/assessments/81");
    const user = userEvent.setup();
    await user.upload(await screen.findByLabelText("Choose a CSV file"), file(SEEDED));
    await user.type(await screen.findByLabelText(/^Eligible students/), "12");
    await user.click(screen.getByRole("button", { name: "Preview" }));
    expect(await screen.findByText("This matches what is already saved. Nothing will change.")).toBeInTheDocument();
    const declared = screen.getByRole("checkbox", { name: /separate administration with the same scores/ });
    expect(declared).not.toBeChecked();
    // Ticked, unticked and ticked again: only the final state is sent.
    await user.click(declared);
    await user.click(declared);
    expect(declared).not.toBeChecked();
    await user.click(declared);
    expect(declared).toBeChecked();
    await user.click(screen.getByRole("button", { name: "Save evidence" }));
    expect(await screen.findByText("Evidence saved: Seeded quiz.")).toBeInTheDocument();
    const commit = calls.find((c) => c.method === "POST" && c.path === "/api/v1/units/81/evidence");
    const body = JSON.parse(commit?.body ?? "{}") as ReturnType<typeof buildPayload>;
    expect(body.instruments[0]?.on_change).toBe("new_administration");
  });

  it("refuses a spreadsheet before anything is sent (AC-13.6)", async () => {
    const calls = stubFetch([signedIn, { method: "GET", path: "/api/v1/units/81", status: 200, body: UNIT }, { method: "GET", path: "/api/v1/units/81/evidence", status: 200, body: EMPTY }]);
    renderAt("/assessments/81");
    const user = userEvent.setup({ applyAccept: false });
    await user.upload(await screen.findByLabelText("Choose a CSV file"), file("a,b", "grades.xlsm"));
    expect(await screen.findByText("The file was not accepted. Nothing was sent.")).toBeInTheDocument();
    expect(calls.some((c) => c.method === "POST")).toBe(false);
  });

  it("shows another section's refusal and nothing else (AC-03.1)", async () => {
    stubFetch([
      signedIn,
      { method: "GET", path: "/api/v1/units/82", status: 403, body: { type: "about:blank", title: "Forbidden", status: 403, detail: "You do not have permission for this action." } },
      { method: "GET", path: "/api/v1/units/82/evidence", status: 403, body: { type: "about:blank", title: "Forbidden", status: 403, detail: "You do not have permission for this action." } },
    ]);
    renderAt("/assessments/82");
    expect(await screen.findByText("You do not have permission for this action.")).toBeInTheDocument();
    expect(screen.queryByLabelText("Choose a CSV file")).toBeNull();
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Assessment");
  });

  it("lists the instructor's sections", async () => {
    stubFetch([signedIn, { method: "GET", path: "/api/v1/assessments", status: 200, body: [{ ...UNIT, instruments: 2 }] }]);
    renderAt("/assessments");
    expect(await screen.findByRole("link", { name: "CSC 201-01" })).toHaveAttribute("href", "/assessments/81");
    expect(screen.getByRole("cell", { name: "2 instruments" })).toBeInTheDocument();
    expect(within(screen.getByRole("navigation", { name: "Main" })).getByRole("link", { name: "Assessments" })).toBeInTheDocument();
  });
});


describe("the R-02 rules in the adapter library (AC-17.4, I-5 part; D-117)", () => {
  it("classifies the R-02 example and keeps only the anonymous tally", async () => {
    const { classify, tally } = await import("./r02");
    const rows = [
      { testStudent: true, score: "9" },
      { withdrawn: true, score: "7" },
      { excused: true, score: "" },
      { missing: true, score: "0" },
      { missing: true, score: "0" },
      { missing: true, score: "" },
      { submittedUngraded: true, score: null },
      { score: "0" },
      ...Array.from({ length: 8 }, () => ({ score: "10" })),
      ...Array.from({ length: 10 }, () => ({ score: "8" })),
      ...Array.from({ length: 7 }, () => ({ score: "6" })),
    ];
    const { scores, exclusions } = tally(rows);
    // A numeric score present, including an auto-assigned 0, is valid; first match wins.
    expect(Object.fromEntries(scores)).toEqual({ "0": 3, "10": 8, "8": 10, "6": 7 });
    expect(Object.fromEntries(exclusions)).toEqual({ test_student: 1, withdrawn: 1, excused: 1, missing: 1, ungraded: 1 });
    // N = 28 and T = 101 on the 0 – 5 scale (maximum 10): attainment 101/28 (3.61).
    const n = [...scores.values()].reduce((a, b) => a + b, 0);
    const t = [...scores.entries()].reduce((sum, [s, c]) => sum + (Number(s) / 10) * 5 * c, 0);
    expect([n, t]).toEqual([28, 101]);
    // The precedence for the remaining cases.
    expect(classify({ score: "complete" })).toEqual({ valid: false, reason: "non_numeric" });
    expect(classify({ score: "  " })).toEqual({ valid: false, reason: "no_score" });
    expect(classify({ missing: true, submittedUngraded: true })).toEqual({ valid: false, reason: "missing" });
    expect(classify({ excused: true, testStudent: true })).toEqual({ valid: false, reason: "test_student" });
  });
});
