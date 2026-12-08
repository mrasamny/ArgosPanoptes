import { QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App, makeQueryClient } from "../App";
import { setCsrfToken } from "../api/client";
import { ExportButton } from "../reports/ExportDialog";
import { session, stubFetch, type FakeRoute } from "../test/fetch";
import { FindingsButton } from "./FindingsPanel";
import { STUDENT_WARNING } from "./data";

/** I-9: the findings panel (UI design §12), the findings page and the export dialog
 * (UI design §13). Synthetic data only. */

function wrap(node: ReactNode) {
  return render(
    <MemoryRouter>
      <QueryClientProvider client={makeQueryClient()}>{node}</QueryClientProvider>
    </MemoryRouter>,
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
  setCsrfToken(null);
});

const link = { result_status: "finalized", as_of_revision_no: 812, as_of: "2025-12-12T15:00:00Z", term: "Fall 2025", with_sessions: false, snapshot_id: null, snapshot_finalized_at: null, period: null };
const FINDING = {
  id: 31,
  level: "plo",
  subject: "CS PLO 2",
  author: "K. Lee",
  mine: true,
  body: "Design scores improved after the new studio.",
  needs_review: false,
  created_at: "2025-12-14T10:00:00Z",
  updated_at: "2025-12-14T10:00:00Z",
  version: 1,
  unit_id: null,
  course_id: null,
  clo_id: null,
  plo_id: 7,
  program_id: 4,
  term_id: 9,
  period_id: null,
  full_detail_only: null,
  link,
};
const OTHER_PLO = { ...FINDING, id: 32, plo_id: 8, body: "About PLO 3." };
const COURSE = { ...FINDING, id: 34, level: "course", subject: "CSC 320", plo_id: null, program_id: null, course_id: 3, full_detail_only: true, body: "Course note." };

describe("findings (UI design §12; AC-32.1 – AC-32.4)", () => {
  it("lists a result's findings with their links, warns against student information, and saves a new one linked to the result", async () => {
    const calls = stubFetch([
      { method: "GET", path: "/api/v1/findings/programs/4", status: 200, body: { can_write: true, findings: [FINDING, OTHER_PLO] } },
      { method: "POST", path: "/api/v1/findings", status: 201, body: { id: 40 } },
    ]);
    wrap(<FindingsButton scope={{ kind: "program", program: 4, scope: { term: 9, sessions: false, basis: "official" } }} target={{ level: "plo", plo: 7 }} title="PLO 2 · CS" linkedTo="the official results for Fall 2025 as they are now" />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: "Findings (1)" }));
    const dialog = await screen.findByRole("dialog", { name: "Findings · PLO 2 · CS" });
    expect(within(dialog).getByText(STUDENT_WARNING)).toBeInTheDocument();
    expect(within(dialog).getByText("A new finding is linked to the official results for Fall 2025 as they are now.")).toBeInTheDocument();
    expect(within(dialog).getByText(FINDING.body)).toBeInTheDocument();
    expect(within(dialog).queryByText("About PLO 3.")).toBeNull();
    expect(within(dialog).getByText(/linked to official results for Fall 2025, as finalized up to/)).toBeInTheDocument();
    await user.type(within(dialog).getByLabelText(/New finding/), "Studio sections did better.");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    await waitFor(() => expect(calls.some((c) => c.method === "POST")).toBe(true));
    const sent = JSON.parse(calls.find((c) => c.method === "POST")?.body ?? "{}") as Record<string, unknown>;
    expect(sent).toMatchObject({ level: "plo", plo_id: 7, program_id: 4, term_id: 9, sessions: false, basis: "official", snapshot_id: null, body: "Studio sections did better." });
  });

  it("says when a course finding is shown only to full-detail viewers (D-135)", async () => {
    stubFetch([{ method: "GET", path: "/api/v1/findings/courses/3", status: 200, body: { can_write: false, findings: [COURSE] } }]);
    wrap(<FindingsButton scope={{ kind: "course", course: 3, scope: { term: 9, sessions: false, basis: "official" } }} target={{ level: "course" }} title="CSC 320" linkedTo="x" />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: "Findings (1)" }));
    expect(await screen.findByText(/Shown only to people with full detail of this course/)).toBeInTheDocument();
  });

  it("shows no button when there is nothing to read and the viewer may not write", async () => {
    stubFetch([{ method: "GET", path: "/api/v1/findings/programs/4", status: 200, body: { can_write: false, findings: [] } }]);
    wrap(<FindingsButton scope={{ kind: "program", program: 4, scope: { term: 9, sessions: false, basis: "official" } }} target={{ level: "program" }} title="CS" linkedTo="x" />);
    await waitFor(() => expect(screen.queryByRole("button")).toBeNull());
  });

  it("lists your findings with those needing review first, and rewriting one sends the version read", async () => {
    const flagged = { ...FINDING, id: 33, needs_review: true, body: "This finding's text was removed because evidence it covered was removed under BR-R08. Please rewrite it." };
    const calls = stubFetch([
      { method: "GET", path: "/api/v1/auth/session", status: 200, body: session({ navigation: ["home", "reports"] }) },
      { method: "GET", path: "/api/v1/findings/mine", status: 200, body: [flagged, FINDING] },
      { method: "PATCH", path: "/api/v1/findings/33", status: 200, body: { ...flagged, needs_review: false, body: "Rewritten.", version: 2 } },
    ]);
    render(
      <MemoryRouter initialEntries={["/findings"]}>
        <App client={makeQueryClient()} />
      </MemoryRouter>,
    );
    expect(await screen.findByRole("heading", { name: "Your findings" })).toBeInTheDocument();
    expect(await screen.findByText(/1 finding needs your review/)).toBeInTheDocument();
    expect(screen.getByText(/Needs your review: the text was removed/)).toBeInTheDocument();
    expect(screen.queryByText(flagged.body)).toBeNull();
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Rewrite" }));
    const dialog = await screen.findByRole("dialog", { name: /Rewrite finding · CS PLO 2/ });
    await user.type(within(dialog).getByLabelText(/Finding text/), "Rewritten.");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    await waitFor(() => expect(calls.some((c) => c.method === "PATCH")).toBe(true));
    const patch = calls.find((c) => c.method === "PATCH");
    expect(patch?.headers.get("If-Match")).toBe("1");
  });
});

describe("export (UI design §13; AC-33.2, AC-31.4)", () => {
  const exportRoutes = (summary: Record<string, unknown>): FakeRoute[] => [
    { method: "GET", path: "/api/v1/reports/periods", status: 200, body: [{ id: 5, code: "FA25", name: "Fall 2025", term_id: 9, sessions: false }] },
    { method: "GET", path: "/api/v1/reports/programs/4/snapshots", status: 200, body: [] },
    { method: "GET", path: "/api/v1/exports/programs/4/summary", status: 200, body: { filename: "CS_Fall-2025_preliminary_20251214.zip", period: "Fall 2025", files: ["report.md"], ...summary } },
  ];

  it("says before download that the package is preliminary and for restricted distribution", async () => {
    const calls = stubFetch(exportRoutes({ preliminary: true, small_population: true }));
    wrap(<ExportButton program={4} term={9} programLabel="CS Computer Science" />);
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Export…" }));
    const dialog = await screen.findByRole("dialog", { name: "Export · CS Computer Science" });
    expect(within(dialog).getByRole("radio", { name: "Current preliminary results · Fall 2025" })).toBeChecked();
    expect(await within(dialog).findByText(/Preliminary: every file is labelled preliminary/)).toBeInTheDocument();
    expect(within(dialog).getByText(/Contains small-population detail — restricted distribution/)).toBeInTheDocument();
    expect(within(dialog).getByText("Your view applies: values hidden from you are hidden in the export.")).toBeInTheDocument();
    const summary = calls.find((c) => c.path === "/api/v1/exports/programs/4/summary");
    expect(summary).toBeDefined();
  });

  it("offers no package before a period exists", async () => {
    stubFetch([
      { method: "GET", path: "/api/v1/reports/periods", status: 200, body: [] },
      { method: "GET", path: "/api/v1/reports/programs/4/snapshots", status: 200, body: [] },
    ]);
    wrap(<ExportButton program={4} term={9} programLabel="CS" />);
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Export…" }));
    expect(await screen.findByText("To export, an Administrator first defines a period for this term.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Download ZIP" })).toBeDisabled();
  });
});
