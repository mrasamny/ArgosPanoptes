import createClient, { type Middleware } from "openapi-fetch";
import type { components, paths } from "./schema";

export type Session = components["schemas"]["SessionResponse"];

/** RFC 9457 problem details returned by every API error (ADR-011). */
export interface Problem {
  type: string;
  title: string;
  status: number;
  detail?: string;
  errors?: Record<string, unknown>;
  /** A stable reason the client can act on, such as `correction_required`. */
  code?: string;
}

export class ApiError extends Error {
  readonly problem: Problem;
  constructor(problem: Problem) {
    super(problem.detail ?? problem.title);
    this.problem = problem;
  }
  get status() {
    return this.problem.status;
  }
}

// The session's CSRF token is kept in memory only, never in browser storage.
let csrfToken: string | null = null;
export function setCsrfToken(token: string | null) {
  csrfToken = token;
}

const SAFE = new Set(["GET", "HEAD", "OPTIONS"]);

const csrf: Middleware = {
  onRequest({ request }) {
    if (!SAFE.has(request.method) && csrfToken) {
      request.headers.set("X-CSRF-Token", csrfToken);
    }
    return request;
  },
};

/** Typed client generated from the OpenAPI document (architecture §5.2). Same-origin only. */
export const api = createClient<paths>({
  baseUrl: globalThis.location?.origin ?? "",
  credentials: "same-origin",
  // Resolved at call time, so tests can replace fetch.
  fetch: (request) => globalThis.fetch(request),
});
api.use(csrf);

export function toProblem(error: unknown, status: number): Problem {
  if (error && typeof error === "object" && "status" in error && "title" in error) {
    return error as Problem;
  }
  return { type: "about:blank", title: "Request failed", status, detail: "The request could not be completed." };
}
