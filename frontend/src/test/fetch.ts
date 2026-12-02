import { vi } from "vitest";

export interface FakeRoute {
  method: string;
  path: string;
  status: number;
  body?: unknown;
}

/** A fetch stub for component tests: answers listed routes, records requests. Synthetic only. */
export function stubFetch(routes: FakeRoute[]) {
  const calls: { method: string; path: string; headers: Headers; body: string | null }[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const request = input instanceof Request ? input : new Request(new URL(String(input), "http://localhost"), init);
    const url = new URL(request.url);
    const body = request.method === "GET" ? null : await request.clone().text();
    calls.push({ method: request.method, path: url.pathname, headers: request.headers, body });
    const route = routes.find((r) => r.method === request.method && r.path === url.pathname);
    if (!route) return new Response(JSON.stringify({ status: 404, title: "Not Found" }), { status: 404 });
    const type = route.status >= 400 ? "application/problem+json" : "application/json";
    return new Response(route.body === undefined ? null : JSON.stringify(route.body), {
      status: route.status,
      headers: { "Content-Type": type },
    });
  });
  vi.stubGlobal("fetch", fetchMock);
  return calls;
}

export function session(overrides: Record<string, unknown> = {}) {
  return {
    user: { id: 7, username: "synthetic-director", display_name: "Synthetic Director" },
    auth_method: "local",
    mfa_satisfied: false,
    must_change_password: false,
    roles: [],
    is_instructor: false,
    navigation: ["home"],
    csrf_token: "csrf-token-for-tests",
    idle_timeout_seconds: 1800,
    absolute_expires_at: new Date(Date.now() + 12 * 3600_000).toISOString(),
    ...overrides,
  };
}
