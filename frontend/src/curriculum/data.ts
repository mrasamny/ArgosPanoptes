import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { call, type Schemas, type Term } from "../admin/data";

export type ProgramSummary = Schemas["ProgramSummary"];
export type CourseItem = Schemas["CourseItem"];
export type CourseDetail = Schemas["CourseDetail"];
export type OutcomeItem = Schemas["OutcomeItem"];
export type OutcomeVersion = Schemas["OutcomeVersion"];
export type CurriculumMap = Schemas["CurriculumMap"];
export type Confirmation = Schemas["Confirmation"];

export const CKEYS = {
  programs: ["curriculum", "programs"] as const,
  courses: ["curriculum", "courses"] as const,
  course: (id: number) => ["curriculum", "courses", id] as const,
  clos: (course: number, term: number) => ["curriculum", "courses", course, "clos", term] as const,
  plos: (program: number, term: number) => ["curriculum", "programs", program, "plos", term] as const,
  targets: (program: number, term: number) => ["curriculum", "programs", program, "targets", term] as const,
  categories: (program: number, term: number) => ["curriculum", "programs", program, "categories", term] as const,
  map: (program: number, term: number) => ["curriculum", "programs", program, "map", term] as const,
  confirmations: (program: number) => ["curriculum", "programs", program, "confirmations"] as const,
  expected: (program: number, scope: string) => ["curriculum", "programs", program, "expected", scope] as const,
  all: ["curriculum"] as const,
};

export function useCurriculumPrograms() {
  return useQuery({ queryKey: CKEYS.programs, queryFn: () => call(api.GET("/api/v1/curriculum/programs")) });
}

/** Terms (not sessions): versions take effect from a term (database design §5.3). */
export function termsOnly(terms: Term[]): Term[] {
  return terms.filter((t) => t.parent_term_id === null || t.parent_term_id === undefined);
}

/** The view defaults to the latest active term, else the latest term. */
export function defaultTermId(terms: Term[]): number | null {
  const list = termsOnly(terms);
  const active = list.filter((t) => t.status === "active");
  const pick = (active.length ? active : list).at(-1);
  return pick ? pick.id : null;
}

export function termOptions(terms: Term[], after?: number | null) {
  return termsOnly(terms)
    .filter((t) => after === undefined || after === null || (t.sequence ?? 0) > after)
    .map((t) => ({ value: String(t.id), label: `${t.name} (${t.code})` }));
}

export const SOURCE: Record<string, string> = {
  institution: "Institution default",
  program: "Program",
  plo: "This outcome",
  clo: "This CLO",
};

export const MEASURES: { key: "mean_target" | "observation_threshold" | "percentage_target"; label: string }[] = [
  { key: "mean_target", label: "Mean target" },
  { key: "observation_threshold", label: "Observation threshold" },
  { key: "percentage_target", label: "Percentage target (%)" },
];
