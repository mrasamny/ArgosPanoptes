import { parseCsv, toCsv } from "../curriculum/csv";
import { parseDecimal } from "./decimal";
import { addScore, INSTRUMENT_TYPES, REASONS, TYPES_BY_LEVEL, type ComponentType, type DraftComponent, type DraftInstrument, type InstrumentType, type Level, type Reason } from "./evidence";

/** The standardized anonymous CSV (US-14, AC-14.1): one row per score, per group of equal
 * scores, or per group of excluded observations. It is read and checked in the browser;
 * the file itself never leaves this computer (AC-13.11). */
export const COLUMNS = [
  "instrument",
  "instrument_type",
  "evidence_type",
  "group_graded",
  "assessment_date",
  "component",
  "level",
  "component_type",
  "max_score",
  "min_score",
  "score",
  "count",
  "exclusion",
] as const;

export const MAX_BYTES = 2 * 1024 * 1024;
const MAX_ROWS = 50_000;

/** A template with synthetic examples: an exam with a total and two questions, a rubric
 * with a minimum level of 1, individual scores, grouped scores and excluded observations. */
export function templateCsv(): string {
  const rows: string[][] = [
    [...COLUMNS],
    ["Midterm exam", "exam", "direct", "no", "2025-10-14", "Total", "total", "score", "100", "", "88", "", ""],
    ["Midterm exam", "", "", "", "", "Total", "", "", "", "", "72.5", "", ""],
    ["Midterm exam", "", "", "", "", "Total", "", "", "", "", "95", "3", ""],
    ["Midterm exam", "", "", "", "", "Total", "", "", "", "", "", "1", "excused"],
    ["Midterm exam", "", "", "", "", "Question 1", "item", "question", "10", "", "8", "4", ""],
    ["Midterm exam", "", "", "", "", "Question 1", "", "", "", "", "10", "2", ""],
    ["Lab report", "rubric", "direct", "no", "", "Overall", "total", "rubric_total", "4", "1", "3", "9", ""],
    ["Lab report", "", "", "", "", "Overall", "", "", "", "", "4", "6", ""],
    ["Lab report", "", "", "", "", "Overall", "", "", "", "", "", "2", "missing"],
  ];
  return toCsv(rows);
}

export const INSTRUCTIONS = [
  "One row per score, or per group of equal scores with their count. Leave count empty for a single score.",
  "For observations that are not scored, leave score empty and give the reason in exclusion: excused, missing, ungraded, no_score or non_numeric.",
  "Repeat the instrument and component names on every row. The type, evidence type, maximum and other settings only need to appear once.",
  "level is total (one score for the whole instrument) or item (a question or rubric criterion). min_score is for rubrics whose lowest level is above 0.",
  "Do not include student names, IDs, emails or anything else about a student. Do not put statistics in names.",
  "The number of eligible students is entered on the next screen, not in the file.",
];

const SPREADSHEET = /\.(xlsx|xlsm|xlsb|xls|xltm|xltx|xlam|ods|zip|docm)$/i;
const EXCLUSIONS = new Set<string>(REASONS.map((r) => r.value));
const TYPES = new Set<string>(INSTRUMENT_TYPES.map((t) => t.value));

/** Refuses an unsuitable file before parsing (AC-13.6): spreadsheets and macro-enabled
 * files, archives, oversized files and files that are not UTF-8 text. */
export async function readFile(file: File): Promise<{ text: string } | { error: string }> {
  if (SPREADSHEET.test(file.name)) return { error: "This is a spreadsheet, macro-enabled or archive file. Save it as CSV (comma-separated values) and choose that file." };
  if (!/\.(csv|txt)$/i.test(file.name)) return { error: "Choose a .csv file made from the template." };
  if (file.size > MAX_BYTES) return { error: "The file is larger than 2 MB." };
  const bytes = new Uint8Array(await file.arrayBuffer());
  const zip = bytes[0] === 0x50 && bytes[1] === 0x4b;
  const ole = bytes[0] === 0xd0 && bytes[1] === 0xcf && bytes[2] === 0x11 && bytes[3] === 0xe0;
  if (zip || ole) return { error: "This file is a spreadsheet or archive, not a CSV file. Save it as CSV and choose that file." };
  if (bytes.includes(0)) return { error: "This is not a text CSV file." };
  try {
    return { text: new TextDecoder("utf-8", { fatal: true }).decode(bytes) };
  } catch {
    return { error: "This file is not UTF-8 text. Save it as CSV UTF-8 and choose it again." };
  }
}

interface Settings {
  [key: string]: string;
}

/** Reads the standardized CSV into the working model. Any problem refuses the whole file,
 * with the line numbers to fix; messages never quote a score. */
export function parseStandardCsv(text: string): { instruments: DraftInstrument[]; errors: string[] } {
  const errors: string[] = [];
  if ((text.match(/"/g)?.length ?? 0) % 2 === 1) return { instruments: [], errors: ["The file is malformed: a quoted value is not closed."] };
  const table = parseCsv(text);
  const header = (table[0] ?? []).map((h) => h.trim().toLowerCase());
  const missing = COLUMNS.filter((c) => !header.includes(c));
  if (missing.length) return { instruments: [], errors: [`The header is missing: ${missing.join(", ")}. Use the template.`] };
  const extra = header.filter((h) => h && !(COLUMNS as readonly string[]).includes(h));
  if (extra.length) return { instruments: [], errors: [`The file has columns the template does not: ${extra.join(", ")}. Remove them; never add student information.`] };
  if (table.length - 1 > MAX_ROWS) return { instruments: [], errors: [`The file has more than ${MAX_ROWS} rows.`] };
  if (table.length < 2) return { instruments: [], errors: ["The file has no rows."] };

  const instruments = new Map<string, { settings: Settings; line: number; components: Map<string, { settings: Settings; line: number; scores: Map<string, number>; exclusions: Map<Reason, number> }> }>();
  const at = (row: string[], column: string) => (row[header.indexOf(column)] ?? "").trim();
  // Settings may be given on any one row; a different value on another row is an error.
  const settle = (into: Settings, row: string[], columns: string[], line: number, label: string) => {
    for (const c of columns) {
      const v = at(row, c);
      if (!v) continue;
      const prior = into[c];
      if (prior === undefined) into[c] = v;
      else if (prior.toLowerCase() !== v.toLowerCase()) errors.push(`Line ${line}: ${c} for ${label} differs from an earlier row.`);
    }
  };

  table.slice(1).forEach((row, index) => {
    const line = index + 2;
    const name = at(row, "instrument").replace(/\s+/g, " ");
    const component = at(row, "component").replace(/\s+/g, " ");
    if (!name || !component) return errors.push(`Line ${line}: instrument and component are required.`);
    if (name.length > 100 || component.length > 100) return errors.push(`Line ${line}: names have at most 100 characters.`);
    const iKey = name.toLowerCase();
    let inst = instruments.get(iKey);
    if (!inst) instruments.set(iKey, (inst = { settings: { instrument: name }, line, components: new Map() }));
    settle(inst.settings, row, ["instrument_type", "evidence_type", "group_graded", "assessment_date"], line, name);
    const cKey = component.toLowerCase();
    let comp = inst.components.get(cKey);
    if (!comp) inst.components.set(cKey, (comp = { settings: { component }, line, scores: new Map(), exclusions: new Map() }));
    settle(comp.settings, row, ["level", "component_type", "max_score", "min_score"], line, `${name}: ${component}`);

    const score = at(row, "score");
    const exclusion = at(row, "exclusion").toLowerCase();
    const countText = at(row, "count");
    const count = countText === "" ? 1 : /^\d{1,6}$/.test(countText) ? Number(countText) : NaN;
    if (!Number.isInteger(count) || count < 1) return errors.push(`Line ${line}: count must be a whole number of at least 1.`);
    if (score && exclusion) return errors.push(`Line ${line}: give a score or an exclusion, not both.`);
    if (exclusion) {
      if (!EXCLUSIONS.has(exclusion)) return errors.push(`Line ${line}: exclusion must be excused, missing, ungraded, no_score or non_numeric.`);
      const reason = exclusion as Reason;
      comp.exclusions.set(reason, (comp.exclusions.get(reason) ?? 0) + count);
      return;
    }
    if (!score) return errors.push(`Line ${line}: give a score, or an exclusion reason.`);
    if (parseDecimal(score) === null) return errors.push(`Line ${line}: the score is not a number (use digits and a point, such as 7.5). Put grades that are not numbers under exclusion as non_numeric.`);
    addScore(comp.scores, score, count);
  });

  const out: DraftInstrument[] = [];
  for (const inst of instruments.values()) {
    const s = inst.settings;
    const label = s.instrument ?? "";
    const instrumentType = (s.instrument_type ?? "other").toLowerCase();
    if (!TYPES.has(instrumentType)) errors.push(`${label}: instrument_type must be exam, quiz, assignment, project, rubric or other.`);
    const evidenceType = (s.evidence_type ?? "direct").toLowerCase();
    if (evidenceType !== "direct" && evidenceType !== "indirect") errors.push(`${label}: evidence_type must be direct or indirect.`);
    const grouped = (s.group_graded ?? "no").toLowerCase();
    if (!["yes", "no"].includes(grouped)) errors.push(`${label}: group_graded must be yes or no.`);
    const date = s.assessment_date ?? null;
    if (date !== null && !/^\d{4}-\d{2}-\d{2}$/.test(date)) errors.push(`${label}: assessment_date must be written YYYY-MM-DD.`);
    const components: DraftComponent[] = [];
    for (const comp of inst.components.values()) {
      const c = comp.settings;
      const title = c.component ?? "";
      const where = `${label}: ${title}`;
      const level = (c.level ?? "total").toLowerCase() as Level;
      if (level !== "total" && level !== "item") {
        errors.push(`${where}: level must be total or item.`);
        continue;
      }
      const type = (c.component_type ?? TYPES_BY_LEVEL[level][0]?.value ?? "score").toLowerCase() as ComponentType;
      if (!TYPES_BY_LEVEL[level].some((t) => t.value === type)) errors.push(`${where}: a ${level}-level component cannot be a ${type}.`);
      const max = parseDecimal(c.max_score ?? "");
      const min = parseDecimal(c.min_score || "0");
      if (max === null || max <= 0n) errors.push(`${where}: max_score is required and must be above 0 (AC-17.3).`);
      else if (min === null || min < 0n || min >= max) errors.push(`${where}: min_score must be 0 or more and below max_score.`);
      components.push({ key: title, title, level, componentType: type, max: c.max_score ?? "", min: c.min_score || "0", scores: comp.scores, exclusions: comp.exclusions });
    }
    out.push({ key: label, name: label, instrumentType: instrumentType as InstrumentType, assessmentDate: date, evidenceType: evidenceType as "direct" | "indirect", groupGraded: grouped === "yes", components });
  }
  return errors.length ? { instruments: [], errors: errors.slice(0, 20) } : { instruments: out, errors: [] };
}
