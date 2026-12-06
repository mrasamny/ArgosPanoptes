/** A small RFC 4180 CSV reader and writer. Files are read in the browser and held only in
 * memory (architecture §8.2); nothing is uploaded as a file. */
export function parseCsv(text: string): string[][] {
  const rows: string[][] = [];
  let row: string[] = [];
  let field = "";
  let quoted = false;
  const input = text.replace(/^\uFEFF/, "");
  for (let i = 0; i < input.length; i++) {
    const ch = input[i];
    if (quoted) {
      if (ch === '"' && input[i + 1] === '"') {
        field += '"';
        i++;
      } else if (ch === '"') {
        quoted = false;
      } else {
        field += ch;
      }
    } else if (ch === '"') {
      quoted = true;
    } else if (ch === ",") {
      row.push(field);
      field = "";
    } else if (ch === "\n" || ch === "\r") {
      if (ch === "\r" && input[i + 1] === "\n") i++;
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
    } else {
      field += ch;
    }
  }
  if (field !== "" || row.length) {
    row.push(field);
    rows.push(row);
  }
  return rows.filter((r) => r.some((f) => f.trim() !== ""));
}

export function toCsv(rows: string[][]): string {
  const cell = (v: string) => (/[",\r\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);
  return rows.map((r) => r.map(cell).join(",")).join("\r\n") + "\r\n";
}

export const COURSE_COLUMNS = ["subject", "number", "title", "credits", "owning_unit", "first_term", "status", "curricula", "responsible_program"] as const;

export interface CourseRow {
  line: number;
  subject: string;
  number: string;
  title: string;
  credits: string;
  owning_unit: string;
  first_term: string;
  status: string;
  curricula: { program: string; term: string; requirement: string }[];
  responsible_program: string;
  problem: string | null;
}

/** AC-11.8 rows: the course, its curricula ("PROGRAM:TERM:required; …") and an optional
 * responsible program. The browser checks the shape; the server decides validity. */
export function readCourseRows(text: string): { rows: CourseRow[]; error: string | null } {
  const table = parseCsv(text);
  if (table.length === 0) return { rows: [], error: "The file is empty." };
  const header = (table[0] ?? []).map((h) => h.trim().toLowerCase());
  const missing = COURSE_COLUMNS.filter((c) => !header.includes(c));
  if (missing.length) return { rows: [], error: `The header is missing: ${missing.join(", ")}. Use the template.` };
  const at = (r: string[], c: string) => (r[header.indexOf(c)] ?? "").trim();
  const rows = table.slice(1).map((r, i): CourseRow => {
    let problem: string | null = null;
    const curricula = at(r, "curricula")
      .split(";")
      .map((s) => s.trim())
      .filter(Boolean)
      .map((entry) => {
        const [program = "", term = "", requirement = ""] = entry.split(":").map((x) => x.trim());
        if (!program || !term || !["required", "elective"].includes(requirement.toLowerCase())) {
          problem = `Curriculum entry "${entry}" is not PROGRAM:TERM:required or elective.`;
        }
        return { program, term, requirement: requirement.toLowerCase() };
      });
    for (const c of ["subject", "number", "title", "credits", "owning_unit", "first_term"]) {
      if (!at(r, c) && !problem) problem = `The ${c.replace("_", " ")} is missing.`;
    }
    return {
      line: i + 2,
      subject: at(r, "subject"),
      number: at(r, "number"),
      title: at(r, "title"),
      credits: at(r, "credits"),
      owning_unit: at(r, "owning_unit"),
      first_term: at(r, "first_term"),
      status: at(r, "status") || "active",
      curricula,
      responsible_program: at(r, "responsible_program"),
      problem,
    };
  });
  const counts = new Map<string, number>();
  for (const r of rows) counts.set(`${r.subject.toUpperCase()} ${r.number}`, (counts.get(`${r.subject.toUpperCase()} ${r.number}`) ?? 0) + 1);
  for (const r of rows) {
    const key = `${r.subject.toUpperCase()} ${r.number}`;
    if (!r.problem && (counts.get(key) ?? 0) > 1) r.problem = `${key} repeats in the file.`;
  }
  return { rows, error: null };
}
