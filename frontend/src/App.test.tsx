import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App, makeQueryClient } from "./App";
import { setCsrfToken } from "./api/client";
import { session, stubFetch } from "./test/fetch";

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
    const calls = stubFetch([{ method: "GET", path: "/api/v1/auth/session", status: 200, body: session({ idle_timeout_seconds: 150 }) }]);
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
