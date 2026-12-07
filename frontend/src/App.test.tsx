import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App, makeQueryClient } from "./App";
import { setCsrfToken } from "./api/client";
import { RENEW_FAILED } from "./shell/SessionTimeout";
import { SIGN_OUT_FAILED } from "./shell/session";
import { session, stubFetch, type FakeRoute } from "./test/fetch";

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

describe("sign-in", () => {
  it("redirects to sign-in when there is no session, with labelled fields", async () => {
    stubFetch([{ method: "GET", path: "/api/v1/auth/session", status: 401, body: { status: 401, title: "Unauthorized" } }]);
    renderAt("/");
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.getByLabelText(/Username/)).toHaveAttribute("autocomplete", "username");
    expect(screen.getByLabelText(/Password/)).toHaveAttribute("type", "password");
    expect(document.title).toBe("Sign in — Argos Program Assessment");
  });

  it("shows the server's single failure message and clears the password", async () => {
    const detail = "Sign-in failed. Check your username and password, or try again later.";
    stubFetch([
      { method: "GET", path: "/api/v1/auth/session", status: 401, body: { status: 401, title: "Unauthorized" } },
      { method: "POST", path: "/api/v1/auth/login", status: 401, body: { type: "about:blank", title: "Unauthorized", status: 401, detail } },
    ]);
    renderAt("/sign-in");
    const user = userEvent.setup();
    await user.type(await screen.findByLabelText(/Username/), "synthetic-user");
    await user.type(screen.getByLabelText(/Password/), "Not-the-right-passphrase");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(detail);
    expect(screen.getByLabelText(/Password/)).toHaveValue("");
  });

  it("signs in and shows only the header areas the session allows", async () => {
    stubFetch([
      { method: "GET", path: "/api/v1/auth/session", status: 401, body: { status: 401, title: "Unauthorized" } },
      { method: "POST", path: "/api/v1/auth/login", status: 200, body: session() },
    ]);
    renderAt("/sign-in");
    const user = userEvent.setup();
    await user.type(await screen.findByLabelText(/Username/), "synthetic-director");
    await user.type(screen.getByLabelText(/Password/), "Synthetic-passphrase-for-tests-1");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByRole("heading", { name: /Welcome, Synthetic Director/ })).toBeInTheDocument();
    const nav = screen.getByRole("navigation", { name: "Main" });
    expect(nav).toHaveTextContent("Home");
    expect(nav).not.toHaveTextContent("Admin");
    expect(document.title).toBe("Home — Argos Program Assessment");
  });
});

describe("signed-in shell", () => {
  it("sends the CSRF token on state-changing requests", async () => {
    const calls = stubFetch([
      { method: "GET", path: "/api/v1/auth/session", status: 200, body: session() },
      { method: "POST", path: "/api/v1/auth/logout", status: 204 },
    ]);
    renderAt("/");
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: /Account menu/ }));
    await user.click(await screen.findByRole("menuitem", { name: "Sign out" }));
    await waitFor(() => expect(calls.some((c) => c.path === "/api/v1/auth/logout")).toBe(true));
    const logout = calls.find((c) => c.path === "/api/v1/auth/logout");
    expect(logout?.headers.get("X-CSRF-Token")).toBe("csrf-token-for-tests");
    expect(await screen.findByText("You have signed out.")).toBeInTheDocument();
  });

  it("sends a user who must change their password to the password page", async () => {
    stubFetch([{ method: "GET", path: "/api/v1/auth/session", status: 200, body: session({ must_change_password: true }) }]);
    renderAt("/");
    expect(await screen.findByRole("heading", { name: "Change password" })).toBeInTheDocument();
    expect(screen.getByText("Choose a new password to continue")).toBeInTheDocument();
  });

  it("has a skip link, a help panel toggle and a breadcrumb landmark", async () => {
    stubFetch([{ method: "GET", path: "/api/v1/auth/session", status: 200, body: session() }]);
    renderAt("/account/password");
    expect(await screen.findByRole("link", { name: "Skip to main content" })).toHaveAttribute("href", "#main");
    expect(screen.getByRole("navigation", { name: "Breadcrumb" })).toBeInTheDocument();
    const help = screen.getByRole("button", { name: "Help" });
    const user = userEvent.setup();
    const expanded = help.getAttribute("aria-expanded");
    await user.click(help);
    expect(help.getAttribute("aria-expanded")).not.toBe(expanded);
  });

  it("warns two minutes before the idle limit and keeps the session on request", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    // Each answer carries a fresh server deadline, as the real API does.
    const calls = stubFetch([{ method: "GET", path: "/api/v1/auth/session", status: 200, body: () => session({ idle_timeout_seconds: 150 }) }]);
    renderAt("/");
    await screen.findByRole("heading", { name: /Welcome/ });
    await vi.advanceTimersByTimeAsync(31_000);
    const dialog = await screen.findByRole("alertdialog", { name: "Still there?" });
    expect(dialog).toHaveTextContent(/signed out in [12]:\d\d for security/);
    const before = calls.length;
    screen.getByRole("button", { name: "Stay signed in" }).click();
    await waitFor(() => expect(calls.length).toBeGreaterThan(before));
    await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument());
    vi.useRealTimers();
  });
});

const SESSION_PATH = "/api/v1/auth/session";
const LOGOUT_PATH = "/api/v1/auth/logout";

async function chooseSignOut() {
  const user = userEvent.setup();
  await user.click(await screen.findByRole("button", { name: /Account menu/ }));
  await user.click(await screen.findByRole("menuitem", { name: "Sign out" }));
}

describe("sign-out is shown only when the server confirms it (REV-028 I0-001)", () => {
  it.each([
    ["refuses it", { method: "POST", path: LOGOUT_PATH, status: 403, body: { type: "about:blank", title: "Forbidden", status: 403 } }],
    ["fails", { method: "POST", path: LOGOUT_PATH, status: 500, body: { type: "about:blank", title: "Internal Server Error", status: 500 } }],
    ["cannot be reached", { method: "POST", path: LOGOUT_PATH, status: 0, networkError: true }],
  ] as [string, FakeRoute][])("stays signed in and says so when the server %s", async (_, logout) => {
    const calls = stubFetch([{ method: "GET", path: SESSION_PATH, status: 200, body: session() }, { method: "GET", path: "/api/v1/tasks", status: 200, body: [] }, logout]);
    renderAt("/");
    await chooseSignOut();
    expect(await screen.findByRole("alert")).toHaveTextContent(SIGN_OUT_FAILED);
    expect(screen.queryByText("You have signed out.")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /Welcome/ })).toBeInTheDocument();
    // The CSRF token is kept, so trying again sends it.
    await chooseSignOut();
    await waitFor(() => expect(calls.filter((c) => c.path === LOGOUT_PATH)).toHaveLength(2));
    expect(calls.filter((c) => c.path === LOGOUT_PATH).at(-1)?.headers.get("X-CSRF-Token")).toBe("csrf-token-for-tests");
  });

  it("treats a session the server no longer has as signed out", async () => {
    stubFetch([
      { method: "GET", path: SESSION_PATH, status: 200, body: session() },
      { method: "POST", path: LOGOUT_PATH, status: 401, body: { type: "about:blank", title: "Unauthorized", status: 401 } },
    ]);
    renderAt("/");
    await chooseSignOut();
    expect(await screen.findByText("You have signed out.")).toBeInTheDocument();
  });
});

describe("the idle deadline moves only when the server confirms a renewal (REV-028 I0-002)", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  async function warningShown(route: FakeRoute) {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    stubFetch([route]);
    renderAt("/");
    await screen.findByRole("heading", { name: /Welcome/ });
    await vi.advanceTimersByTimeAsync(31_000);
    return screen.findByRole("alertdialog", { name: "Still there?" });
  }

  it.each([
    ["cannot be reached", { networkError: true }],
    ["fails", { status: 500, body: { type: "about:blank", title: "Internal Server Error", status: 500 } }],
  ] as [string, Partial<FakeRoute>][])("'Stay signed in' does not extend the session when the server %s", async (_, failure) => {
    const route: FakeRoute = { method: "GET", path: SESSION_PATH, status: 200, body: () => session({ idle_timeout_seconds: 150 }) };
    const dialog = await warningShown(route);
    Object.assign(route, failure);
    within(dialog).getByRole("button", { name: "Stay signed in" }).click();
    expect(await within(dialog).findByText(RENEW_FAILED)).toBeInTheDocument();
    expect(screen.getByRole("alertdialog")).toHaveTextContent(/signed out in 1:\d\d for security/);
  });

  it("'Stay signed in' signs out when the server has already ended the session", async () => {
    const route: FakeRoute = { method: "GET", path: SESSION_PATH, status: 200, body: () => session({ idle_timeout_seconds: 150 }) };
    const dialog = await warningShown(route);
    Object.assign(route, { status: 401, body: { type: "about:blank", title: "Unauthorized", status: 401 } });
    within(dialog).getByRole("button", { name: "Stay signed in" }).click();
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.getByText("You were signed out")).toBeInTheDocument();
  });

  it.each([
    [true, "renewals succeed", false],
    [false, "renewals fail", true],
  ])("with continued activity, when %s the warning appears: %s", async (succeed, _label, warned) => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const route: FakeRoute = { method: "GET", path: SESSION_PATH, status: 200, body: () => session({ idle_timeout_seconds: 600 }) };
    const calls = stubFetch([route]);
    renderAt("/");
    await screen.findByRole("heading", { name: /Welcome/ });
    if (!succeed) route.networkError = true;
    // Eight minutes of steady activity: the warning is due at 8:00 unless renewals succeed.
    for (let minute = 0; minute < 8; minute++) {
      fireEvent.keyDown(window);
      await vi.advanceTimersByTimeAsync(61_000);
    }
    expect(calls.filter((c) => c.path === SESSION_PATH).length).toBeGreaterThan(3);
    if (warned) expect(await screen.findByRole("alertdialog", { name: "Still there?" })).toBeInTheDocument();
    else expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
  });
});
