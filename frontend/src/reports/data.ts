import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { call, type Schemas } from "../admin/data";

export type ResultCard = Schemas["ResultCard"];
export type ProgramReport = Schemas["ProgramReport"];
export type CourseReport = Schemas["CourseReport"];
export type SectionReport = Schemas["SectionReport"];
export type Basis = "official" | "preliminary";
export type SnapshotSummary = Schemas["SnapshotSummary"];
export type SnapshotDetail = Schemas["SnapshotDetail"];
export type FinalizationPreview = Schemas["FinalizationPreview"];

export interface Scope {
  term: number;
  sessions: boolean;
  basis: Basis;
}

export const RKEYS = {
  scope: (term: number) => ["reports", "scope", term] as const,
  program: (id: number, s: Scope) => ["reports", "program", id, s] as const,
  course: (id: number, s: Scope) => ["reports", "course", id, s] as const,
  section: (id: number, basis: Basis) => ["reports", "section", id, basis] as const,
  snapshots: (program: number) => ["reports", "snapshots", program] as const,
  snapshot: (id: number) => ["reports", "snapshot", id] as const,
  periods: ["reports", "periods"] as const,
  preview: (program: number, period: number) => ["reports", "preview", program, period] as const,
};

/** The program's finalized reports, newest first (UI design §11.7). */
export function useSnapshots(program: number) {
  return useQuery({
    queryKey: RKEYS.snapshots(program),
    queryFn: () => call(api.GET("/api/v1/reports/programs/{program_id}/snapshots", { params: { path: { program_id: program } } })),
  });
}

export function useSnapshot(id: number) {
  return useQuery({ queryKey: RKEYS.snapshot(id), queryFn: () => call(api.GET("/api/v1/reports/snapshots/{snapshot_id}", { params: { path: { snapshot_id: id } } })) });
}

/** Periods a program report can be finalized for: one term with none or some sessions. */
export function useReportPeriods() {
  return useQuery({ queryKey: RKEYS.periods, queryFn: () => call(api.GET("/api/v1/reports/periods")) });
}

export function useFinalizationPreview(program: number, period: number | null) {
  return useQuery({
    queryKey: RKEYS.preview(program, period ?? 0),
    enabled: period !== null,
    queryFn: () => call(api.GET("/api/v1/reports/programs/{program_id}/finalization", { params: { path: { program_id: program }, query: { period: period ?? 0 } } })),
  });
}

export function useReportScope(term: number | null) {
  return useQuery({
    queryKey: RKEYS.scope(term ?? 0),
    enabled: term !== null,
    queryFn: () => call(api.GET("/api/v1/reports/scope", { params: { query: { term: term ?? 0 } } })),
  });
}

export function useProgramReport(id: number | null, s: Scope) {
  return useQuery({
    queryKey: RKEYS.program(id ?? 0, s),
    enabled: id !== null,
    queryFn: () => call(api.GET("/api/v1/reports/programs/{program_id}", { params: { path: { program_id: id ?? 0 }, query: s } })),
  });
}

export function useCourseReport(id: number | null, s: Scope) {
  return useQuery({
    queryKey: RKEYS.course(id ?? 0, s),
    enabled: id !== null,
    queryFn: () => call(api.GET("/api/v1/reports/courses/{course_id}", { params: { path: { course_id: id ?? 0 }, query: s } })),
  });
}

export function useSectionReport(id: number | null, basis: Basis) {
  return useQuery({
    queryKey: RKEYS.section(id ?? 0, basis),
    enabled: id !== null,
    queryFn: () => call(api.GET("/api/v1/reports/units/{unit_id}", { params: { path: { unit_id: id ?? 0 }, query: { basis } } })),
  });
}

export const STATUS_TEXT: Record<string, string> = {
  calculated: "Calculated",
  incomplete_coverage: "Incomplete coverage",
  insufficient_evidence: "Insufficient evidence: no valid observations in the mapped evidence",
  not_assessed: "Not assessed: no evidence mapped for this term",
  suppressed: "Suppressed (fewer than 5 observations)",
};

export const REASON: Record<string, string> = {
  test_student: "test student",
  withdrawn: "withdrawn",
  excused: "excused",
  missing: "missing",
  ungraded: "ungraded",
  no_score: "no score",
  non_numeric: "not a number",
};
