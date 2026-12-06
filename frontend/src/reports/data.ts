import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { call, type Schemas } from "../admin/data";

export type ResultCard = Schemas["ResultCard"];
export type ProgramReport = Schemas["ProgramReport"];
export type CourseReport = Schemas["CourseReport"];
export type SectionReport = Schemas["SectionReport"];
export type Basis = "official" | "preliminary";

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
};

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
