import type { components } from "../api/schema";
import { formatDecimal, parseDecimal } from "./decimal";

/** The browser's working model of anonymous evidence (architecture §8.2). Every input route,
 * the standardized CSV and manual entry, produces this model, and `buildPayload` turns it
 * into the one payload the server accepts. It holds scores as counts per value only: no row,
 * no order and no link between components (AC-13.3). It lives in memory only, never in
 * browser storage, and is dropped after saving or cancelling (AC-13.11). */
export type Payload = components["schemas"]["EvidencePayload"];
export type Reason = "excused" | "missing" | "ungraded" | "no_score" | "non_numeric";
export type Level = "total" | "item";
export type ComponentType = "score" | "rubric_total" | "question" | "rubric_criterion";
export type InstrumentType = "exam" | "quiz" | "assignment" | "project" | "rubric" | "other";

export const REASONS: { value: Reason; label: string }[] = [
  { value: "excused", label: "Excused" },
  { value: "missing", label: "Missing" },
  { value: "ungraded", label: "Submitted, not graded" },
  { value: "no_score", label: "No score" },
  { value: "non_numeric", label: "Non-numeric grade" },
];
export const REASON_LABEL: Record<string, string> = {
  test_student: "Test Student",
  withdrawn: "withdrawn",
  excused: "excused",
  missing: "missing",
  ungraded: "not graded",
  no_score: "no score",
  non_numeric: "non-numeric",
};
export const TYPES_BY_LEVEL: Record<Level, { value: ComponentType; label: string }[]> = {
  total: [
    { value: "score", label: "Score" },
    { value: "rubric_total", label: "Rubric total" },
  ],
  item: [
    { value: "question", label: "Question" },
    { value: "rubric_criterion", label: "Rubric criterion" },
  ],
};
export const INSTRUMENT_TYPES: { value: InstrumentType; label: string }[] = [
  { value: "exam", label: "Exam" },
  { value: "quiz", label: "Quiz" },
  { value: "assignment", label: "Assignment" },
  { value: "project", label: "Project" },
  { value: "rubric", label: "Rubric" },
  { value: "other", label: "Other" },
];

export interface DraftComponent {
  key: string;
  title: string;
  level: Level;
  componentType: ComponentType;
  max: string;
  min: string;
  /** Raw score (canonical decimal) → count. */
  scores: Map<string, number>;
  exclusions: Map<Reason, number>;
}

export interface DraftInstrument {
  key: string;
  name: string;
  instrumentType: InstrumentType;
  assessmentDate: string | null;
  evidenceType: "direct" | "indirect";
  groupGraded: boolean;
  components: DraftComponent[];
}

export function n(component: DraftComponent): number {
  let total = 0;
  for (const count of component.scores.values()) total += count;
  return total;
}

/** The largest component N, and that component's title (AC-14.4). */
export function largestN(instruments: DraftInstrument[]): { n: number; title: string } {
  let best = { n: 0, title: "" };
  for (const i of instruments) for (const c of i.components) if (n(c) > best.n) best = { n: n(c), title: c.title };
  return best;
}

export type Declaration =
  | { state: "missing" }
  | { state: "invalid" }
  | { state: "inconsistent"; n: number; title: string }
  | { state: "withheld"; count: number }
  | { state: "accepted"; count: number };

/** AC-14.3, AC-14.4, AC-14.7: a count below the largest component N is refused; no count,
 * or fewer than 5, means the evidence is withheld; otherwise the preview may be shown. */
export function declaration(text: string, instruments: DraftInstrument[]): Declaration {
  const value = text.trim();
  if (!value) return { state: "missing" };
  if (!/^\d{1,5}$/.test(value) || Number(value) > 65535) return { state: "invalid" };
  const count = Number(value);
  const largest = largestN(instruments);
  if (count < largest.n) return { state: "inconsistent", ...largest };
  if (count < 5) return { state: "withheld", count };
  return { state: "accepted", count };
}

/** Adds one observation of a raw score; `text` must already be a valid decimal. */
export function addScore(scores: Map<string, number>, text: string, count = 1) {
  const scaled = parseDecimal(text);
  if (scaled === null) throw new Error("not a decimal");
  const key = formatDecimal(scaled);
  scores.set(key, (scores.get(key) ?? 0) + count);
}

/** The anonymous payload (schema version 1). Frequencies are sorted by value, so the order
 * in which scores were typed or listed is never sent (AC-13.3). */
export function buildPayload(instruments: DraftInstrument[], count: number | null, format: "standard_csv" | "manual", onChange: Record<string, "replace" | "new_administration"> = {}): Payload {
  return {
    schema_version: 1,
    file_format: format,
    eligibility: { basis: "declared", count },
    instruments: instruments.map((i) => ({
      key: i.key,
      name: i.name,
      instrument_type: i.instrumentType,
      assessment_date: i.assessmentDate,
      evidence_type: i.evidenceType,
      group_graded: i.groupGraded,
      on_change: onChange[i.key] ?? null,
      components: i.components.map((c) => {
        const max = parseDecimal(c.max) ?? 0n;
        const min = parseDecimal(c.min || "0") ?? 0n;
        const values = [...c.scores.entries()].map(([s, k]) => ({ scaled: parseDecimal(s) ?? 0n, score: s, count: k }));
        values.sort((a, b) => (a.scaled < b.scaled ? -1 : a.scaled > b.scaled ? 1 : 0));
        return {
          key: c.key,
          title: c.title,
          level: c.level,
          component_type: c.componentType,
          max_score: formatDecimal(max),
          min_score: formatDecimal(min),
          frequencies: values.map((v) => ({ score: v.score, count: v.count })),
          exclusions: REASONS.filter((r) => (c.exclusions.get(r.value) ?? 0) > 0).map((r) => ({ reason: r.value, count: c.exclusions.get(r.value) ?? 0 })),
          // BR-R01: raw values are sent uncapped; the server checks these counts.
          capped_count: values.filter((v) => v.scaled > max).reduce((t, v) => t + v.count, 0),
          floored_count: values.filter((v) => v.scaled < min).reduce((t, v) => t + v.count, 0),
        };
      }),
    })),
  };
}
