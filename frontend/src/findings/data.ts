import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { call, formatDateTime, type Schemas } from "../admin/data";
import type { Basis, Scope } from "../reports/data";

export type Finding = Schemas["Finding"];
export type FindingInput = Schemas["FindingInput"];

/** The report a set of findings belongs to: one request lists every finding on it. */
export type FindingScope =
  | { kind: "unit"; unit: number; basis: Basis }
  | { kind: "course"; course: number; scope: Scope }
  | { kind: "program"; program: number; scope: Scope }
  | { kind: "snapshot"; snapshot: number; program: number };

/** One result on that report. */
export type FindingTarget =
  | { level: "section_clo"; clo: number }
  | { level: "course" }
  | { level: "clo"; clo: number }
  | { level: "plo"; plo: number }
  | { level: "program" };

export const FKEYS = {
  all: ["findings"] as const,
  list: (s: FindingScope) => ["findings", "list", s] as const,
  mine: ["findings", "mine"] as const,
};

async function list(s: FindingScope) {
  switch (s.kind) {
    case "unit":
      return call(api.GET("/api/v1/findings/units/{unit_id}", { params: { path: { unit_id: s.unit }, query: { basis: s.basis } } }));
    case "course":
      return call(api.GET("/api/v1/findings/courses/{course_id}", { params: { path: { course_id: s.course }, query: s.scope } }));
    case "program":
      return call(api.GET("/api/v1/findings/programs/{program_id}", { params: { path: { program_id: s.program }, query: s.scope } }));
    case "snapshot":
      return call(api.GET("/api/v1/findings/snapshots/{snapshot_id}", { params: { path: { snapshot_id: s.snapshot } } }));
  }
}

export function useFindings(s: FindingScope) {
  return useQuery({ queryKey: FKEYS.list(s), queryFn: () => list(s) });
}

export function useMyFindings() {
  return useQuery({ queryKey: FKEYS.mine, queryFn: () => call(api.GET("/api/v1/findings/mine")) });
}

/** The findings on one result of the report. */
export function about(found: Finding[], t: FindingTarget): Finding[] {
  return found.filter((f) => {
    if (f.level !== t.level) return false;
    if (t.level === "section_clo" || t.level === "clo") return f.clo_id === t.clo;
    if (t.level === "plo") return f.plo_id === t.plo;
    return true;
  });
}

/** What a new finding on this result is linked to (AC-32.2). */
export function input(s: FindingScope, t: FindingTarget, body: string): FindingInput {
  const base: FindingInput = { level: t.level, unit_id: null, course_id: null, clo_id: "clo" in t ? t.clo : null, plo_id: "plo" in t ? t.plo : null, program_id: null, term_id: null, sessions: false, snapshot_id: null, basis: null, body };
  switch (s.kind) {
    case "unit":
      return { ...base, unit_id: s.unit, basis: s.basis };
    case "course":
      return { ...base, course_id: s.course, term_id: s.scope.term, sessions: s.scope.sessions, basis: s.scope.basis };
    case "program":
      return { ...base, program_id: s.program, term_id: s.scope.term, sessions: s.scope.sessions, basis: s.scope.basis };
    case "snapshot":
      return { ...base, program_id: s.program, snapshot_id: s.snapshot };
  }
}

export function createFinding(body: FindingInput) {
  return call(api.POST("/api/v1/findings", { body }));
}

export function rewriteFinding(f: Finding, body: string) {
  return call(api.PATCH("/api/v1/findings/{finding_id}", { params: { path: { finding_id: f.id }, header: { "If-Match": String(f.version) } }, body: { body } }));
}

/** The result or report version a finding is linked to, in words (AC-32.2). */
export function linkText(f: Finding): string {
  const l = f.link;
  if (l.snapshot_id) return `the finalized report${l.period ? ` for ${l.period}` : ""} of ${formatDateTime(l.snapshot_finalized_at ?? "")}`;
  const scope = `${l.term ? ` for ${l.term}` : ""}${l.with_sessions ? " including its sessions" : ""}`;
  if (l.result_status === "finalized") return `official results${scope}, as finalized up to ${formatDateTime(l.as_of)}`;
  return `preliminary results${scope} as of ${formatDateTime(l.as_of)}`;
}

/** Where to read the result again. Section findings open from the section's own report. */
export function reportLink(f: Finding): string | null {
  const l = f.link;
  if (l.snapshot_id) return `/reports/snapshots/${l.snapshot_id}`;
  const basis = (l.result_status === "finalized" ? "" : "&basis=preliminary") + (l.with_sessions ? "&sessions=true" : "");
  if (f.level === "plo" || f.level === "program") return `/reports?term=${f.term_id}&program=${f.program_id}${basis}`;
  if (f.level === "course" || f.level === "clo") return `/reports?term=${f.term_id}&course=${f.course_id}${basis}`;
  return null;
}

export const STUDENT_WARNING =
  "Do not include student names, IDs or any information about individual students. Do not quote the statistics of individual small sections.";
