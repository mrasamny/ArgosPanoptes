import { vi } from "vitest";

export interface FakeRoute {
  method: string;
  path: string;
  status: number;
  /** A value, or a function called for each request (for answers that change). */
  body?: unknown;
  /** Simulate a network failure: fetch rejects, as browsers do when the server is unreachable. */
  networkError?: boolean;
}

/** A fetch stub for component tests: answers listed routes, records requests. Synthetic only.
 * The routes array is read on every request, so a test may change it between steps. */
export function stubFetch(routes: FakeRoute[]) {
  const calls: { method: string; path: string; headers: Headers; body: string | null }[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const request = input instanceof Request ? input : new Request(new URL(String(input), "http://localhost"), init);
    const url = new URL(request.url);
    const body = request.method === "GET" ? null : await request.clone().text();
    calls.push({ method: request.method, path: url.pathname, headers: request.headers, body });
    const route = routes.find((r) => r.method === request.method && r.path === url.pathname);
    if (!route) return new Response(JSON.stringify({ status: 404, title: "Not Found" }), { status: 404 });
    if (route.networkError) throw new TypeError("Failed to fetch");
    const type = route.status >= 400 ? "application/problem+json" : "application/json";
    const payload: unknown = typeof route.body === "function" ? (route.body as () => unknown)() : route.body;
    return new Response(payload === undefined ? null : JSON.stringify(payload), {
      status: route.status,
      headers: { "Content-Type": type },
    });
  });
  vi.stubGlobal("fetch", fetchMock);
  return calls;
}

export function session(overrides: Record<string, unknown> = {}) {
  const idle = typeof overrides.idle_timeout_seconds === "number" ? overrides.idle_timeout_seconds : 1800;
  return {
    user: { id: 7, username: "synthetic-director", display_name: "Synthetic Director" },
    auth_method: "local",
    mfa_satisfied: false,
    must_change_password: false,
    totp_required: null,
    roles: [],
    is_instructor: false,
    navigation: ["home"],
    csrf_token: "csrf-token-for-tests",
    idle_timeout_seconds: 1800,
    absolute_expires_at: new Date(Date.now() + 12 * 3600_000).toISOString(),
    idle_expires_at: new Date(Date.now() + idle * 1000).toISOString(),
    ...overrides,
  };
}
