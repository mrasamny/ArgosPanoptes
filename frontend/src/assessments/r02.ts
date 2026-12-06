import { parseDecimal } from "./decimal";
import { addScore, type Reason } from "./evidence";

/** The R-02 exceptional-data rules (BR-R02; methodology M-1.0; D-027, D-059), applied in the
 * browser by the import adapters, the only place this logic exists (architecture §8.1). The
 * Canvas adapters (I-11) classify each student row with it; the anonymous inputs of I-5
 * receive their exclusions already tallied. Rows never leave the browser: only the tally does.
 *
 * Precedence, first match wins: Test Student → withdrawn → excused → a numeric score present
 * (including an auto-assigned 0) is valid → missing → submitted but ungraded → a grade that is
 * not a number → no score. */
export interface Observation {
  testStudent?: boolean;
  withdrawn?: boolean;
  excused?: boolean;
  /** The score as recorded, or null/blank when there is none. */
  score?: string | null;
  missing?: boolean;
  submittedUngraded?: boolean;
}

export type Exclusion = Reason | "test_student" | "withdrawn";
export type Classified = { valid: true; score: string } | { valid: false; reason: Exclusion };

export function classify(o: Observation): Classified {
  if (o.testStudent) return { valid: false, reason: "test_student" };
  if (o.withdrawn) return { valid: false, reason: "withdrawn" };
  if (o.excused) return { valid: false, reason: "excused" };
  const score = (o.score ?? "").trim();
  if (score && parseDecimal(score) !== null) return { valid: true, score };
  if (o.missing) return { valid: false, reason: "missing" };
  if (o.submittedUngraded) return { valid: false, reason: "ungraded" };
  if (score) return { valid: false, reason: "non_numeric" };
  return { valid: false, reason: "no_score" };
}

/** Classifies a component's observations and keeps only the anonymous tally: raw-score
 * frequencies and exclusion counts by reason. Row order and identity are not kept. */
export function tally(observations: Iterable<Observation>) {
  const scores = new Map<string, number>();
  const exclusions = new Map<Exclusion, number>();
  for (const o of observations) {
    const c = classify(o);
    if (c.valid) addScore(scores, c.score);
    else exclusions.set(c.reason, (exclusions.get(c.reason) ?? 0) + 1);
  }
  return { scores, exclusions };
}
