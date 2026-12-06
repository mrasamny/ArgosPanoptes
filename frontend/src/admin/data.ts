import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback } from "react";
import { ApiError, api, toProblem } from "../api/client";
import type { components } from "../api/schema";

export type Schemas = components["schemas"];
export type UserItem = Schemas["UserItem"];
export type UserDetail = Schemas["UserDetail"];
export type OrgUnit = Schemas["OrgUnit"];
export type Program = Schemas["Program"];
export type Term = Schemas["Term"];
export type Period = Schemas["Period"];
export type Agency = Schemas["Agency"];
export type Setting = Schemas["Setting"];
export type AuditEvent = Schemas["AuditEvent"];

interface Result<T> {
  data?: T;
  error?: unknown;
  response: Response;
}

/** Resolve an openapi-fetch call: the data, or an ApiError carrying the problem details. */
export async function call<T>(request: Promise<Result<T>>): Promise<T> {
  const { data, error, response } = await request;
  if (error !== undefined || !response.ok) throw new ApiError(toProblem(error, response.status));
  return data as T;
}

/** The record's version for If-Match (architecture §16). */
export function ifMatch(version: number) {
  return { "If-Match": String(version) };
}

export function problemText(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 412) return "Someone else changed this record. It has been reloaded; check it and try again.";
    return error.problem.detail ?? error.problem.title;
  }
  return "The request could not be completed. Try again.";
}

/** Shared reference lists used by several administration screens. */
export const KEYS = {
  users: ["admin", "users"] as const,
  user: (id: number) => ["admin", "users", id] as const,
  units: ["admin", "org-units"] as const,
  programs: ["admin", "programs"] as const,
  terms: ["admin", "terms"] as const,
  periods: ["admin", "periods"] as const,
  frameworks: ["admin", "frameworks"] as const,
  settings: ["admin", "settings"] as const,
  audit: ["admin", "audit"] as const,
};


export function useUnits() {
  return useQuery({ queryKey: KEYS.units, queryFn: () => call(api.GET("/api/v1/org-units")) });
}

export function usePrograms() {
  return useQuery({ queryKey: KEYS.programs, queryFn: () => call(api.GET("/api/v1/programs")) });
}

export function useTerms() {
  return useQuery({ queryKey: KEYS.terms, queryFn: () => call(api.GET("/api/v1/terms")) });
}

/** Invalidate one or more cached lists after a change. */
export function useInvalidate() {
  const client = useQueryClient();
  return useCallback(
    (...keys: readonly (readonly unknown[])[]) => Promise.all(keys.map((queryKey) => client.invalidateQueries({ queryKey }))),
    [client],
  );
}

export function formatDateTime(value: string) {
  return new Date(value).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}
