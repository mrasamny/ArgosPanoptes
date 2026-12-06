import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App, makeQueryClient } from "../App";
import { setCsrfToken } from "../api/client";
import { OIDC_FAILED } from "../shell/SignInPage";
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

const ADMIN = session({
  mfa_satisfied: true,
  roles: [{ role: "administrator", access: "manage", scope_type: "institution" }],
  navigation: ["home", "curriculum", "sections", "admin"],
});

const signedIn = (s: unknown): FakeRoute => ({ method: "GET", path: "/api/v1/auth/session", status: 200, body: s });
const signedOut: FakeRoute = { method: "GET", path: "/api/v1/auth/session", status: 401, body: { status: 401, title: "Unauthorized" } };

function user(overrides: Record<string, unknown> = {}) {
  return {
    id: 21,
    username: "klee",
    display_name: "Dr. K. Lee",
    email: "klee@example.test",
    status: "active",
    local_login_enabled: true,
    oidc_login_enabled: true,
    is_break_glass: false,
    section_count: 0,
    roles: [{ id: 5, role: "director", access: "manage", scope_type: "program", program_id: 3, org_unit_id: null, scope_code: "BSCS", scope_name: "BS Computer Science", granted_at: "2026-12-01T10:00:00+00:00" }],
    version: 4,
    identities: [],
    has_local_password: true,
    must_change_password: false,
    totp_enrolled: false,
    ...overrides,
  };
}

describe("sign-in methods", () => {
  it("offers single sign-on when configured and reports a failed attempt generically", async () => {
    stubFetch([signedOut, { method: "GET", path: "/api/v1/auth/methods", status: 200, body: { local: true, oidc: true } }]);
    renderAt("/sign-in?oidc=failed");
    expect(await screen.findByRole("link", { name: "Sign in with DSU single sign-on" })).toHaveAttribute("href", "/api/v1/auth/oidc/start");
    expect(screen.getByRole("alert")).toHaveTextContent(OIDC_FAILED);
  });

  it("keeps local sign-in behind a break-glass disclosure when it is disabled globally", async () => {
    stubFetch([signedOut, { method: "GET", path: "/api/v1/auth/methods", status: 200, body: { local: false, oidc: true } }]);
    renderAt("/sign-in");
    expect(await screen.findByText("Break-glass sign-in (Administrators only)")).toBeInTheDocument();
    expect(screen.getByLabelText(/Username/)).not.toBeVisible();
  });
});

describe("Administrator TOTP (AC-02.4)", () => {
  it("sends an Administrator without TOTP to enrolment, then home after a valid code", async () => {
    const pending = session({ totp_required: "enrol", roles: [{ role: "administrator", access: "manage", scope_type: "institution" }] });
    const routes: FakeRoute[] = [
      signedIn(pending),
      { method: "POST", path: "/api/v1/auth/totp/enrolment", status: 200, body: { secret: "JBSWY3DPEHPK3PXP", otpauth_uri: "otpauth://totp/Argos:x?secret=JBSWY3DPEHPK3PXP" } },
      { method: "POST", path: "/api/v1/auth/totp", status: 200, body: ADMIN },
    ];
    const calls = stubFetch(routes);
    renderAt("/admin/users");
    expect(await screen.findByRole("heading", { name: "Set up two-step verification" })).toBeInTheDocument();
    const u = userEvent.setup();
    await u.click(screen.getByRole("button", { name: "Set up an authenticator" }));
    expect(await screen.findByText("JBSW Y3DP EHPK 3PXP")).toBeInTheDocument();
    routes[0] = signedIn(ADMIN);
    await u.type(screen.getByLabelText(/Six-digit code/), "123456");
    await u.click(screen.getByRole("button", { name: "Verify" }));
    expect(await screen.findByRole("heading", { name: /Welcome/ })).toBeInTheDocument();
    const verify = calls.find((c) => c.path === "/api/v1/auth/totp");
    expect(verify?.body).toBe(JSON.stringify({ code: "123456" }));
    expect(verify?.headers.get("X-CSRF-Token")).toBe("csrf-token-for-tests");
  });
});

describe("Admin area", () => {
  it("shows Admin in the header only for an Administrator with MFA", async () => {
    stubFetch([signedIn(session({ navigation: ["home", "curriculum"] }))]);
    renderAt("/admin");
    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeInTheDocument();
    expect(within(screen.getByRole("navigation", { name: "Main" })).queryByRole("link", { name: "Admin" })).toBeNull();
  });

  it("lists the administration screens", async () => {
    stubFetch([signedIn(ADMIN)]);
    renderAt("/admin");
    expect(await screen.findByRole("heading", { name: "Admin", level: 1 })).toBeInTheDocument();
    for (const name of ["Users and roles", "Terms, sessions and periods", "Colleges, departments and programs", "Frameworks", "Settings", "Audit log"]) {
      expect(screen.getByRole("link", { name: new RegExp(name) })).toBeInTheDocument();
    }
    expect(document.title).toBe("Admin — Argos Program Assessment");
  });

  it("creates a user and shows the one-time password once", async () => {
    const calls = stubFetch([
      signedIn(ADMIN),
      { method: "GET", path: "/api/v1/users", status: 200, body: { items: [user()], total: 1, limit: 25, offset: 0 } },
      { method: "POST", path: "/api/v1/users", status: 201, body: { ...user({ id: 22, display_name: "A. Rivera", roles: [] }), one_time_password: "Synthetic-one-time-pass" } },
    ]);
    renderAt("/admin/users");
    expect(await screen.findByRole("link", { name: "Dr. K. Lee" })).toBeInTheDocument();
    expect(screen.getByText("Director · manage · Program: BS Computer Science")).toBeInTheDocument();
    const u = userEvent.setup();
    await u.click(screen.getByRole("button", { name: "Add user" }));
    await u.type(screen.getByLabelText(/Display name/), "A. Rivera");
    await u.type(screen.getByLabelText(/^Username/), "arivera");
    await u.click(screen.getByRole("button", { name: "Create user" }));
    expect(await screen.findByText("Synthetic-one-time-pass")).toBeInTheDocument();
    expect(calls.find((c) => c.method === "POST")?.body).toBe(JSON.stringify({ username: "arivera", display_name: "A. Rivera", email: null }));
  });

  it("confirms deactivation, states its effect and sends the version", async () => {
    const calls = stubFetch([
      signedIn(ADMIN),
      { method: "GET", path: "/api/v1/users/21", status: 200, body: user() },
      { method: "POST", path: "/api/v1/users/21/deactivate", status: 200, body: { sessions_ended: 2 } },
    ]);
    renderAt("/admin/users/21");
    const u = userEvent.setup();
    await u.click(await screen.findByRole("button", { name: "Deactivate" }));
    const dialog = await screen.findByRole("alertdialog");
    expect(dialog).toHaveTextContent("both local and OIDC sign-in are refused");
    await u.click(within(dialog).getByRole("button", { name: "Confirm" }));
    expect(await screen.findByText("The user was deactivated.")).toBeInTheDocument();
    const sent = calls.find((c) => c.path === "/api/v1/users/21/deactivate");
    expect(sent?.headers.get("If-Match")).toBe("4");
  });

  it("states that turning off one sign-in method ends only its sessions", async () => {
    stubFetch([signedIn(ADMIN), { method: "GET", path: "/api/v1/users/21", status: 200, body: user() }]);
    renderAt("/admin/users/21");
    expect(await screen.findByText(/ends this user's OIDC sessions only/)).toBeInTheDocument();
    const u = userEvent.setup();
    await u.click(screen.getByRole("checkbox", { name: "OIDC sign-in" }));
    expect(await screen.findByRole("alertdialog")).toHaveTextContent("Their local sign-in, if enabled, still works.");
  });

  describe("editing a term (AC-05.4, REV-031 I2-002)", () => {
    const term = (overrides: Record<string, unknown> = {}) => ({
      id: 9,
      parent_term_id: null,
      code: "SP2026",
      name: "Spring 2026",
      term_type: "spring",
      academic_year: "2025-2026",
      start_date: "2026-01-12",
      end_date: "2026-05-08",
      sequence: 11,
      effective_sequence: 11,
      status: "planned",
      submission_deadline: null,
      version: 3,
      ...overrides,
    });
    const periods: FakeRoute = { method: "GET", path: "/api/v1/periods", status: 200, body: [] };

    it("changes a planned term's sequence with the version and shows the new order", async () => {
      const routes: FakeRoute[] = [
        signedIn(ADMIN),
        periods,
        { method: "GET", path: "/api/v1/terms", status: 200, body: [term()] },
        { method: "PATCH", path: "/api/v1/terms/9", status: 200, body: term({ sequence: 12, effective_sequence: 12, version: 4 }) },
      ];
      const calls = stubFetch(routes);
      renderAt("/admin/terms");
      const u = userEvent.setup();
      await u.click(await screen.findByRole("button", { name: "Edit Spring 2026" }));
      const sequence = screen.getByLabelText(/^Sequence/);
      await u.clear(sequence);
      await u.type(sequence, "12");
      routes[2] = { method: "GET", path: "/api/v1/terms", status: 200, body: [term({ sequence: 12, effective_sequence: 12, version: 4 })] };
      await u.click(screen.getByRole("button", { name: "Save" }));
      expect(await screen.findByText("Spring 2026 was saved.")).toBeInTheDocument();
      const sent = calls.find((c) => c.method === "PATCH");
      expect(sent?.headers.get("If-Match")).toBe("3");
      expect(JSON.parse(String(sent?.body))).toMatchObject({ sequence: 12 });
      expect(await screen.findByRole("cell", { name: "12" })).toBeInTheDocument();
    });

    it("does not offer a sequence change for an active term", async () => {
      const calls = stubFetch([
        signedIn(ADMIN),
        periods,
        { method: "GET", path: "/api/v1/terms", status: 200, body: [term({ status: "active" })] },
        { method: "PATCH", path: "/api/v1/terms/9", status: 200, body: term({ status: "active", name: "Spring 2026 (main)", version: 4 }) },
      ]);
      renderAt("/admin/terms");
      const u = userEvent.setup();
      await u.click(await screen.findByRole("button", { name: "Edit Spring 2026" }));
      expect(screen.queryByLabelText(/^Sequence/)).toBeNull();
      expect(screen.getByText("Sequence 11 is fixed because the term is active.")).toBeInTheDocument();
      await u.click(screen.getByRole("button", { name: "Save" }));
      await waitFor(() => expect(calls.some((c) => c.method === "PATCH")).toBe(true));
      expect(JSON.parse(String(calls.find((c) => c.method === "PATCH")?.body))).not.toHaveProperty("sequence");
    });

    it("gives the conflict guidance for a stale edit", async () => {
      stubFetch([
        signedIn(ADMIN),
        periods,
        { method: "GET", path: "/api/v1/terms", status: 200, body: [term()] },
        { method: "PATCH", path: "/api/v1/terms/9", status: 412, body: { status: 412, title: "Precondition Failed" } },
      ]);
      renderAt("/admin/terms");
      const u = userEvent.setup();
      await u.click(await screen.findByRole("button", { name: "Edit Spring 2026" }));
      await u.click(screen.getByRole("button", { name: "Save" }));
      expect(await screen.findByText("Someone else changed this record. It has been reloaded; check it and try again.")).toBeInTheDocument();
    });
  });

  it("changes a setting from a chosen term", async () => {
    const calls = stubFetch([
      signedIn(ADMIN),
      {
        method: "GET",
        path: "/api/v1/settings",
        status: 200,
        body: {
          small_population_k: 5,
          settings: [{ key: "instrument_share_threshold", label: "Instrument share warning (%)", default: "50", versions: [{ version_no: 1, value: "50", effective_from_term_id: null, effective_from_code: null, revision_no: 1 }] }],
        },
      },
      { method: "GET", path: "/api/v1/terms", status: 200, body: [{ id: 9, parent_term_id: null, code: "FA2025", name: "Fall 2025", term_type: "fall", academic_year: "2025-2026", start_date: "2025-08-25", end_date: "2025-12-12", sequence: 10, effective_sequence: 10, status: "active", submission_deadline: null, version: 1 }] },
      { method: "POST", path: "/api/v1/settings/instrument_share_threshold", status: 201, body: { revision_no: 7 } },
    ]);
    renderAt("/admin/settings");
    expect(await screen.findByText("5 students · fixed, not configurable")).toBeInTheDocument();
    const u = userEvent.setup();
    await u.click(screen.getByRole("button", { name: "Change Instrument share warning (%)" }));
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent("Finalized results keep the values they were finalized with.");
    const value = within(dialog).getByLabelText(/New value/);
    await u.clear(value);
    await u.type(value, "95");
    await u.selectOptions(within(dialog).getByLabelText(/Effective from term/), "9");
    await u.click(within(dialog).getByRole("button", { name: "Save" }));
    await waitFor(() => expect(calls.some((c) => c.path === "/api/v1/settings/instrument_share_threshold")).toBe(true));
    expect(calls.find((c) => c.method === "POST")?.body).toBe(JSON.stringify({ value: "95", effective_from_term_id: 9 }));
  });
});
