import { useQuery } from "@tanstack/react-query";
import { useState, type ChangeEvent, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { Link } from "react-router";
import { api } from "../api/client";
import adminStyles from "../admin/admin.module.css";
import { call, problemText, useInvalidate, useTerms, useUnits } from "../admin/data";
import { Breadcrumb } from "../shell/Layout";
import { useSession } from "../shell/session";
import { Alert, Button, SelectField, TextField, tableStyles, usePageTitle } from "../ui";
import styles from "./curriculum.module.css";
import { COURSE_COLUMNS, readCourseRows, toCsv, type CourseRow } from "./csv";
import { CKEYS, termOptions, useCurriculumPrograms } from "./data";

type Message = { tone: "success" | "error"; text: string } | null;

/** S-16 Courses (UI design §9.4): every course, its curriculum programs and responsible
 * program; adding a course; bulk course import (§10.3). */
export function CoursesPage() {
  usePageTitle("Courses and CLOs");
  const courses = useQuery({ queryKey: CKEYS.courses, queryFn: () => call(api.GET("/api/v1/courses")) });
  const programs = useCurriculumPrograms();
  const { data: session } = useSession();
  const isAdmin = session?.navigation.includes("admin") ?? false;
  const canCreate = isAdmin || (programs.data ?? []).some((p) => p.can_manage);
  const [message, setMessage] = useState<Message>(null);

  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Curriculum", to: "/curriculum" }, { label: "Courses and CLOs" }]} />
      <h1>Courses and CLOs</h1>
      {message && <Alert tone={message.tone} title={message.text} />}
      {canCreate && <AddCourse isAdmin={isAdmin} onMessage={setMessage} />}
      {courses.isError && <Alert tone="error" title={problemText(courses.error)} />}
      {courses.data && (
        <div className={tableStyles.wrap}>
          <table className={tableStyles.table}>
            <caption>Courses</caption>
            <thead>
              <tr>
                <th scope="col">Course</th>
                <th scope="col">Title</th>
                <th scope="col">Owning unit</th>
                <th scope="col">Programs</th>
                <th scope="col">Responsible</th>
              </tr>
            </thead>
            <tbody>
              {courses.data.map((c) => (
                <tr key={c.id}>
                  <th scope="row">
                    <Link to={`/curriculum/courses/${c.id}`}>
                      {c.subject} {c.number}
                    </Link>
                  </th>
                  <td>
                    {c.title}
                    {c.status === "inactive" && <span className={styles.flag}>inactive</span>}
                  </td>
                  <td>{c.owning_unit_name}</td>
                  <td>{c.programs.map((p) => p.code).join(", ") || "—"}</td>
                  <td>
                    {c.responsible_program_code ?? (
                      <>
                        <span aria-hidden="true">⚠ </span>Pending assignment
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {canCreate && <ImportCourses isAdmin={isAdmin} onMessage={setMessage} />}
    </>
  );
}

function AddCourse({ isAdmin, onMessage }: { isAdmin: boolean; onMessage: (m: Message) => void }) {
  const invalidate = useInvalidate();
  const units = useUnits();
  const terms = useTerms();
  const programs = useCurriculumPrograms();
  const manageable = (programs.data ?? []).filter((p) => p.can_manage);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ subject: "", number: "", title: "", credits: "3", unit: "", first: "", program: "", requirement: "required", responsible: false });
  const [error, setError] = useState<string | null>(null);
  const set = (key: keyof typeof form) => (value: string) => setForm((f) => ({ ...f, [key]: value }));

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const created = await call(
        api.POST("/api/v1/courses", {
          body: {
            subject: form.subject,
            number: form.number,
            title: form.title,
            credits: form.credits,
            owning_unit_id: Number(form.unit),
            first_effective_term_id: Number(form.first),
            inclusions: form.program ? [{ program_id: Number(form.program), effective_from_term_id: Number(form.first), requirement: form.requirement as "required" }] : [],
            responsible_program_id: isAdmin && form.responsible && form.program ? Number(form.program) : null,
            status: "active",
          },
        }),
      );
      setOpen(false);
      onMessage({ tone: "success", text: `${form.subject.toUpperCase()} ${form.number} was added${isAdmin && form.responsible && form.program ? "" : " (pending assignment of a responsible program)"}.` });
      await invalidate(CKEYS.courses);
      void created;
    } catch (err) {
      setError(problemText(err));
    }
  }

  if (!open) {
    return (
      <p className={styles.actions}>
        <Button onPress={() => setOpen(true)}>Add course</Button>
      </p>
    );
  }
  return (
    <Form className={adminStyles.form} onSubmit={(e) => void submit(e)} aria-labelledby="add-course-heading">
      <h2 id="add-course-heading">Add course</h2>
      {error && <Alert tone="error" title={error} />}
      <div className={adminStyles.inline}>
        <TextField label="Subject" value={form.subject} onChange={set("subject")} isRequired />
        <TextField label="Number" value={form.number} onChange={set("number")} isRequired />
        <TextField label="Credits" value={form.credits} onChange={set("credits")} inputMode="decimal" isRequired />
      </div>
      <TextField label="Title" value={form.title} onChange={set("title")} isRequired />
      <SelectField label="Owning unit" value={form.unit} onChange={set("unit")} placeholder="Choose a unit" options={(units.data ?? []).map((u) => ({ value: String(u.id), label: u.name }))} isRequired />
      <SelectField label="First effective term" value={form.first} onChange={set("first")} placeholder="Choose a term" options={termOptions(terms.data ?? [])} isRequired />
      <div className={adminStyles.inline}>
        <SelectField
          label="Include in curriculum of"
          value={form.program}
          onChange={set("program")}
          placeholder={isAdmin ? "No curriculum yet" : "Choose a program"}
          options={manageable.map((p) => ({ value: String(p.id), label: `${p.name} (${p.code})` }))}
          isRequired={!isAdmin}
          description="From the first effective term."
        />
        <SelectField label="Requirement" value={form.requirement} onChange={set("requirement")} options={[{ value: "required", label: "Required" }, { value: "elective", label: "Elective" }]} />
      </div>
      {isAdmin && form.program && (
        <p>
          <label>
            <input type="checkbox" checked={form.responsible} onChange={(e) => setForm((f) => ({ ...f, responsible: e.target.checked }))} /> Make this program responsible for the course
          </label>
        </p>
      )}
      {!isAdmin && <p className={styles.help}>Only an Administrator assigns a responsible program; until then the course is pending assignment.</p>}
      <div className={styles.actions}>
        <Button type="submit">Add course</Button>
        <Button variant="secondary" onPress={() => setOpen(false)}>
          Cancel
        </Button>
      </div>
    </Form>
  );
}

type Outcome = { line: number; course: string; created: boolean; reason: string | null };

/** Bulk course import (UI design §10.3; AC-11.8, AC-11.9). The file is read in this
 * browser; only its rows are sent, and each row is applied atomically. */
function ImportCourses({ isAdmin, onMessage }: { isAdmin: boolean; onMessage: (m: Message) => void }) {
  const invalidate = useInvalidate();
  const [rows, setRows] = useState<CourseRow[] | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [results, setResults] = useState<Outcome[] | null>(null);
  const [busy, setBusy] = useState(false);
  const valid = rows?.filter((r) => !r.problem) ?? [];
  const skipped = rows?.filter((r) => r.problem) ?? [];

  async function choose(e: ChangeEvent<HTMLInputElement>) {
    setResults(null);
    setFileError(null);
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    if (file.size > 1024 * 1024) {
      setFileError("The file is larger than 1 MB.");
      return;
    }
    const { rows: read, error } = readCourseRows(await file.text());
    setFileError(error);
    setRows(error ? null : read);
  }

  async function confirm() {
    if (!rows) return;
    setBusy(true);
    try {
      const r = await call(
        api.POST("/api/v1/courses/import", {
          body: {
            rows: valid.map((r) => ({
              subject: r.subject,
              number: r.number,
              title: r.title,
              credits: r.credits,
              owning_unit: r.owning_unit,
              first_term: r.first_term,
              status: r.status,
              curricula: r.curricula,
              responsible_program: r.responsible_program,
            })),
          },
        }),
      );
      const outcomes: Outcome[] = [
        ...r.results.flatMap((x) => {
          const row = valid[x.row - 1];
          return row ? [{ line: row.line, course: `${row.subject} ${row.number}`, created: x.created, reason: x.reason ?? null }] : [];
        }),
        ...skipped.map((row) => ({ line: row.line, course: `${row.subject} ${row.number}`, created: false, reason: row.problem })),
      ].sort((a, b) => a.line - b.line);
      setResults(outcomes);
      setRows(null);
      const rejected = outcomes.filter((o) => !o.created).length;
      onMessage({ tone: rejected ? "error" : "success", text: `${r.created} course${r.created === 1 ? "" : "s"} created; ${rejected} row${rejected === 1 ? "" : "s"} rejected.` });
      await invalidate(CKEYS.courses);
    } catch (err) {
      onMessage({ tone: "error", text: problemText(err) });
    } finally {
      setBusy(false);
    }
  }

  const template = URL.createObjectURL(
    new Blob([toCsv([[...COURSE_COLUMNS], ["CSC", "410", "Synthetic Course", "3", "CMP", "FA2025", "active", "CS:FA2025:required; MATH:FA2025:elective", isAdmin ? "CS" : ""]])], { type: "text/csv" }),
  );
  const rejectedCsv = results
    ? URL.createObjectURL(new Blob([toCsv([["line", "course", "reason"], ...results.filter((r) => !r.created).map((r) => [String(r.line), r.course, r.reason ?? ""])])], { type: "text/csv" }))
    : null;

  return (
    <section className={adminStyles.section} aria-labelledby="import-heading">
      <h2 id="import-heading">Import courses</h2>
      <ol>
        <li>
          <a href={template} download="course-import-template.csv">
            Download the template
          </a>{" "}
          (curricula as <code>PROGRAM:TERM:required</code>, separated by semicolons{isAdmin ? "" : "; only Administrators name a responsible program"}).
        </li>
        <li>
          <label htmlFor="course-file">Choose a CSV file</label>{" "}
          <input id="course-file" type="file" accept=".csv,text/csv" onChange={(e) => void choose(e)} />
          <span className={styles.help}> The file is read in this browser and is not uploaded.</span>
        </li>
      </ol>
      {fileError && <Alert tone="error" title={fileError} />}
      {rows && (
        <>
          <div className={tableStyles.wrap}>
            <table className={tableStyles.table}>
              <caption>Rows in the file</caption>
              <thead>
                <tr>
                  <th scope="col">Line</th>
                  <th scope="col">Course</th>
                  <th scope="col">Curricula</th>
                  <th scope="col">Check</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.line}>
                    <td>{r.line}</td>
                    <th scope="row">
                      {r.subject} {r.number} {r.title}
                    </th>
                    <td>{r.curricula.map((c) => `${c.program} (${c.requirement})`).join(", ") || "—"}</td>
                    <td>{r.problem ? `✗ ${r.problem}` : "✓ Ready"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p>The server checks each row again; a row it rejects creates nothing.</p>
          <div className={styles.actions}>
            <Button onPress={() => void confirm()} isDisabled={busy || valid.length === 0}>
              Create {valid.length} valid row{valid.length === 1 ? "" : "s"}; {skipped.length} will be skipped
            </Button>
            <Button variant="secondary" onPress={() => setRows(null)}>
              Cancel
            </Button>
          </div>
        </>
      )}
      {results && (
        <>
          <div className={tableStyles.wrap}>
            <table className={tableStyles.table}>
              <caption>Import result</caption>
              <thead>
                <tr>
                  <th scope="col">Line</th>
                  <th scope="col">Course</th>
                  <th scope="col">Result</th>
                </tr>
              </thead>
              <tbody>
                {results.map((r) => (
                  <tr key={r.line}>
                    <td>{r.line}</td>
                    <th scope="row">{r.course}</th>
                    <td>{r.created ? "✓ Created" : `✗ Rejected: ${r.reason}`}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {rejectedCsv && results.some((r) => !r.created) && (
            <p>
              <a href={rejectedCsv} download="rejected-rows.csv">
                Download the rejected rows with reasons
              </a>
            </p>
          )}
        </>
      )}
    </section>
  );
}
