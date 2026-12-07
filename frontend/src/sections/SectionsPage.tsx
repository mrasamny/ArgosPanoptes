import { useQuery } from "@tanstack/react-query";
import { useState, type ChangeEvent, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { Link, useSearchParams } from "react-router";
import { api } from "../api/client";
import adminStyles from "../admin/admin.module.css";
import { call, problemText, useInvalidate, useTerms } from "../admin/data";
import { parseCsv, toCsv } from "../curriculum/csv";
import styles from "../curriculum/curriculum.module.css";
import { CKEYS, defaultTermId } from "../curriculum/data";
import { TermPicker } from "../curriculum/TermPicker";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, CheckboxField, SelectField, TextField, tableStyles, usePageTitle } from "../ui";
import { CreateInstructor } from "./InstructorDialog";
import { SKEYS, STATUS, sectionLabel, useSections, type Section } from "./data";

type Message = { tone: "success" | "error"; text: string } | null;

const TABS = [
  { key: "sections", label: "Sections" },
  { key: "groups", label: "Groups" },
  { key: "instructors", label: "Instructors" },
  { key: "progress", label: "Progress" },
] as const;

/** S-18 Term sections (UI design §10.1): sections, groups, instructor accounts and the
 * progress view (§8.1), for a chosen term. */
export function SectionsPage() {
  const terms = useTerms();
  const [params] = useSearchParams();
  const tab = TABS.find((t) => t.key === params.get("tab"))?.key ?? "sections";
  const [chosen, setChosen] = useState<number | null>(null);
  const termId = chosen ?? defaultTermId(terms.data ?? []);
  const term = terms.data?.find((t) => t.id === termId);
  usePageTitle(`${TABS.find((t) => t.key === tab)?.label} — Sections${term ? ` · ${term.name}` : ""}`);
  const sections = useSections(termId);
  const [message, setMessage] = useState<Message>(null);
  const show = (m: Message) => {
    setMessage(m);
    if (typeof window.scrollTo === "function" && !navigator.userAgent.includes("jsdom")) window.scrollTo(0, 0);
  };

  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Sections" }]} />
      <h1>Sections{term ? ` · ${term.name}` : ""}</h1>
      <nav aria-label="Sections areas">
        <ul className={styles.tabs}>
          {TABS.map((t) => (
            <li key={t.key}>
              <Link to={`?tab=${t.key}`} aria-current={t.key === tab ? "page" : undefined} onClick={() => setMessage(null)}>
                {t.label}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
      <div className={adminStyles.toolbar}>
        <TermPicker label="Term" terms={terms.data ?? []} value={termId} onChange={setChosen} />
      </div>
      {message && <Alert tone={message.tone} title={message.text} />}
      {sections.isError && <Alert tone="error" title={problemText(sections.error)} />}
      {termId !== null && sections.data && (
        <>
          {tab === "sections" && <SectionsTab termId={termId} sections={sections.data} onMessage={show} />}
          {tab === "groups" && <GroupsTab termId={termId} sections={sections.data} onMessage={show} />}
          {tab === "instructors" && <InstructorsTab sections={sections.data} onMessage={show} />}
          {tab === "progress" && <ProgressTab termId={termId} />}
        </>
      )}
    </>
  );
}

function SectionsTab({ termId, sections, onMessage }: { termId: number; sections: Section[]; onMessage: (m: Message) => void }) {
  const [course, setCourse] = useState("");
  const [status, setStatus] = useState("");
  const [instructor, setInstructor] = useState("");
  const courses = [...new Map(sections.map((s) => [s.course_id, `${s.subject} ${s.course_number}`])).entries()];
  const people = [...new Map(sections.flatMap((s) => s.instructors.map((i) => [i.id, i.display_name] as const))).entries()];
  const shown = sections.filter(
    (s) =>
      (!course || s.course_id === Number(course)) &&
      (!status || s.status === status) &&
      (!instructor || (instructor === "none" ? s.instructors.length === 0 : s.instructors.some((i) => i.id === Number(instructor)))),
  );
  return (
    <section aria-labelledby="sections-heading">
      <h2 id="sections-heading">Sections</h2>
      <AddSection termId={termId} onMessage={onMessage} />
      <div className={adminStyles.toolbar}>
        <SelectField label="Course" value={course} onChange={setCourse} placeholder="All courses" options={courses.map(([id, label]) => ({ value: String(id), label }))} />
        <SelectField label="Status" value={status} onChange={setStatus} placeholder="All statuses" options={Object.entries(STATUS).map(([value, label]) => ({ value, label }))} />
        <SelectField label="Instructor" value={instructor} onChange={setInstructor} placeholder="All instructors" options={[{ value: "none", label: "No instructor" }, ...people.map(([id, name]) => ({ value: String(id), label: name }))]} />
      </div>
      {shown.length === 0 ? (
        <p>No section matches.</p>
      ) : (
        <div className={tableStyles.wrap}>
          <table className={tableStyles.table}>
            <caption>Sections in the term</caption>
            <thead>
              <tr>
                <th scope="col">Section</th>
                <th scope="col">CRN</th>
                <th scope="col">Instructors</th>
                <th scope="col">Status</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((s) => (
                <tr key={s.id}>
                  <th scope="row">
                    <Link to={`/sections/${s.id}`}>{sectionLabel(s)}</Link>
                    {s.group_label && <span className={styles.flag}>Group: {s.group_label}</span>}
                  </th>
                  <td>{s.crn ?? "—"}</td>
                  <td>
                    {s.instructors.length ? (
                      s.instructors.map((i) => i.display_name).join(", ")
                    ) : (
                      <>
                        <span aria-hidden="true">⚠ </span>No instructor
                      </>
                    )}
                  </td>
                  <td>
                    {STATUS[s.status] ?? s.status}
                    {s.pending_assignment && <span className={styles.flag}>Course pending assignment</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <ImportSections onMessage={onMessage} />
    </section>
  );
}

function AddSection({ termId, onMessage }: { termId: number; onMessage: (m: Message) => void }) {
  const invalidate = useInvalidate();
  const courses = useQuery({ queryKey: CKEYS.courses, queryFn: () => call(api.GET("/api/v1/courses")) });
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ course: "", number: "", crn: "", canvas: "" });
  const [error, setError] = useState<string | null>(null);
  const set = (key: keyof typeof form) => (value: string) => setForm((f) => ({ ...f, [key]: value }));

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const s = await call(
        api.POST("/api/v1/courses/{course_id}/sections", {
          params: { path: { course_id: Number(form.course) } },
          body: { term_id: termId, section_number: form.number, crn: form.crn.trim() || null, canvas_section_id: form.canvas.trim() || null, instructor_ids: [] },
        }),
      );
      setOpen(false);
      setForm({ course: "", number: "", crn: "", canvas: "" });
      onMessage({ tone: "success", text: `${sectionLabel(s)} was added. Open it to assign instructors.` });
      await invalidate(SKEYS.all);
    } catch (err) {
      setError(problemText(err));
    }
  }

  if (!open) {
    return (
      <p className={styles.actions}>
        <Button onPress={() => setOpen(true)}>Add section</Button>
      </p>
    );
  }
  return (
    <Form className={adminStyles.form} onSubmit={(e) => void submit(e)} aria-labelledby="add-section-heading">
      <h3 id="add-section-heading">Add section</h3>
      {error && <Alert tone="error" title={error} />}
      <SelectField
        label="Course"
        value={form.course}
        onChange={set("course")}
        placeholder="Choose a course"
        options={(courses.data ?? []).filter((c) => c.status === "active").map((c) => ({ value: String(c.id), label: `${c.subject} ${c.number} ${c.title}` }))}
        isRequired
      />
      <div className={adminStyles.inline}>
        <TextField label="Section number" value={form.number} onChange={set("number")} isRequired description='Kept as typed: "01" stays "01".' />
        <TextField label="CRN" value={form.crn} onChange={set("crn")} />
        <TextField label="Canvas section ID" value={form.canvas} onChange={set("canvas")} />
      </div>
      <div className={styles.actions}>
        <Button type="submit">Add</Button>
        <Button variant="secondary" onPress={() => setOpen(false)}>
          Cancel
        </Button>
      </div>
    </Form>
  );
}

const SECTION_COLUMNS = ["subject", "number", "term", "section_number", "crn", "canvas_section_id", "instructors"] as const;

/** Bulk section import (UI design §10.3; AC-11.2): read in this browser; instructors are
 * existing usernames separated by semicolons; no account is created. */
function ImportSections({ onMessage }: { onMessage: (m: Message) => void }) {
  const invalidate = useInvalidate();
  const [rows, setRows] = useState<{ line: number; row: Record<string, unknown>; problem: string | null }[] | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [results, setResults] = useState<{ line: number; label: string; created: boolean; reason: string | null }[] | null>(null);
  const valid = rows?.filter((r) => !r.problem) ?? [];
  const skipped = rows?.filter((r) => r.problem) ?? [];

  async function choose(e: ChangeEvent<HTMLInputElement>) {
    setResults(null);
    setFileError(null);
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    if (file.size > 1024 * 1024) return setFileError("The file is larger than 1 MB.");
    const table = parseCsv(await file.text());
    const header = (table[0] ?? []).map((h) => h.trim().toLowerCase());
    const missing = SECTION_COLUMNS.filter((c) => !header.includes(c));
    if (missing.length) return setFileError(`The header is missing: ${missing.join(", ")}. Use the template.`);
    const at = (r: string[], c: string) => (r[header.indexOf(c)] ?? "").trim();
    const read = table.slice(1).map((r, i) => {
      const row = {
        subject: at(r, "subject"),
        number: at(r, "number"),
        term: at(r, "term"),
        section_number: at(r, "section_number"),
        crn: at(r, "crn") || null,
        canvas_section_id: at(r, "canvas_section_id") || null,
        instructors: at(r, "instructors").split(";").map((u) => u.trim()).filter(Boolean),
      };
      const problem = !row.subject || !row.number || !row.term || !row.section_number ? "Course, term or section number is missing." : null;
      return { line: i + 2, row, problem };
    });
    setRows(read);
  }

  async function confirm() {
    try {
      const r = await call(api.POST("/api/v1/sections/import", { body: { rows: valid.map((v) => v.row as never) } }));
      const label = (row: Record<string, unknown>) => `${String(row.subject)} ${String(row.number)}-${String(row.section_number)} (${String(row.term)})`;
      const outcomes = [
        ...r.results.flatMap((x) => {
          const v = valid[x.row - 1];
          return v ? [{ line: v.line, label: label(v.row), created: x.created, reason: x.reason ?? null }] : [];
        }),
        ...skipped.map((v) => ({ line: v.line, label: label(v.row), created: false, reason: v.problem })),
      ].sort((a, b) => a.line - b.line);
      setResults(outcomes);
      setRows(null);
      const rejected = outcomes.filter((o) => !o.created).length;
      onMessage({ tone: rejected ? "error" : "success", text: `${r.created} section${r.created === 1 ? "" : "s"} created; ${rejected} row${rejected === 1 ? "" : "s"} rejected.` });
      await invalidate(SKEYS.all);
    } catch (err) {
      onMessage({ tone: "error", text: problemText(err) });
    }
  }

  const template = URL.createObjectURL(new Blob([toCsv([[...SECTION_COLUMNS], ["CSC", "201", "FA2025", "01", "41023", "", "arivera; bosei"]])], { type: "text/csv" }));
  return (
    <section className={adminStyles.section} aria-labelledby="import-sections-heading">
      <h3 id="import-sections-heading">Import sections</h3>
      <ol>
        <li>
          <a href={template} download="section-import-template.csv">
            Download the template
          </a>{" "}
          (instructors are existing usernames, separated by semicolons; no account is created).
        </li>
        <li>
          <label htmlFor="section-file">Choose a CSV file</label> <input id="section-file" type="file" accept=".csv,text/csv" onChange={(e) => void choose(e)} />
          <span className={styles.help}> The file is read in this browser and is not uploaded.</span>
        </li>
      </ol>
      {fileError && <Alert tone="error" title={fileError} />}
      {rows && (
        <>
          <ul aria-label="Rows in the file">
            {rows.map((r) => (
              <li key={r.line}>
                Line {r.line}: {String(r.row.subject)} {String(r.row.number)}-{String(r.row.section_number)} — {r.problem ? `✗ ${r.problem}` : "✓ Ready"}
              </li>
            ))}
          </ul>
          <div className={styles.actions}>
            <Button onPress={() => void confirm()} isDisabled={valid.length === 0}>
              Create {valid.length} valid row{valid.length === 1 ? "" : "s"}; {skipped.length} will be skipped
            </Button>
            <Button variant="secondary" onPress={() => setRows(null)}>
              Cancel
            </Button>
          </div>
        </>
      )}
      {results && (
        <ul aria-label="Import result">
          {results.map((r) => (
            <li key={r.line}>
              Line {r.line}: {r.label} — {r.created ? "✓ Created" : `✗ Rejected: ${r.reason}`}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function GroupsTab({ termId, sections, onMessage }: { termId: number; sections: Section[]; onMessage: (m: Message) => void }) {
  const invalidate = useInvalidate();
  const groups = useQuery({ queryKey: SKEYS.groups(termId), queryFn: () => call(api.GET("/api/v1/section-groups", { params: { query: { term: termId } } })) });
  const [label, setLabel] = useState("");
  const [canvas, setCanvas] = useState("");
  const [chosen, setChosen] = useState<number[]>([]);
  const eligible = sections.filter((s) => s.can_manage && s.section_group_id === null);
  const firstCourse = sections.find((s) => s.id === chosen[0])?.course_id;

  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      await call(api.POST("/api/v1/section-groups", { body: { label, canvas_course_id: canvas.trim() || null, section_ids: chosen } }));
      onMessage({ tone: "success", text: `${label} was created.` });
      setLabel("");
      setCanvas("");
      setChosen([]);
      await invalidate(SKEYS.all);
    } catch (err) {
      onMessage({ tone: "error", text: problemText(err) });
    }
  }

  return (
    <section aria-labelledby="groups-heading">
      <h2 id="groups-heading">Groups</h2>
      <p>A group combines sections of one course and term taught in one combined Canvas shell. A section keeps any evidence of its own.</p>
      {groups.data && groups.data.length === 0 && <p>No group in this term.</p>}
      {groups.data && groups.data.length > 0 && (
        <ul>
          {groups.data.map((g) => (
            <li key={g.id}>
              <strong>{g.label}</strong>: {g.subject} {g.course_number} sections {g.sections.map((s) => s.section_number).join(", ")} · {STATUS[g.status] ?? g.status}
            </li>
          ))}
        </ul>
      )}
      {eligible.length >= 2 && (
        <Form className={adminStyles.form} onSubmit={(e) => void submit(e)} aria-labelledby="add-group-heading">
          <h3 id="add-group-heading">Create a group</h3>
          <TextField label="Label" value={label} onChange={setLabel} isRequired />
          <TextField label="Canvas course ID" value={canvas} onChange={setCanvas} />
          <fieldset className={styles.choices}>
            <legend>Sections (one course)</legend>
            {eligible.map((s) => (
              <CheckboxField
                key={s.id}
                label={sectionLabel(s)}
                checked={chosen.includes(s.id)}
                isDisabled={firstCourse !== undefined && s.course_id !== firstCourse}
                onChange={(on) => setChosen((c) => (on ? [...c, s.id] : c.filter((x) => x !== s.id)))}
              />
            ))}
          </fieldset>
          <Button type="submit" isDisabled={chosen.length < 2}>
            Create group
          </Button>
        </Form>
      )}
    </section>
  );
}

function InstructorsTab({ sections, onMessage }: { sections: Section[]; onMessage: (m: Message) => void }) {
  const invalidate = useInvalidate();
  const people = new Map<number, { name: string; username: string; sections: string[] }>();
  for (const s of sections) for (const i of s.instructors) {
    const entry = people.get(i.id) ?? { name: i.display_name, username: i.username, sections: [] };
    entry.sections.push(sectionLabel(s));
    people.set(i.id, entry);
  }
  const manageable = sections.filter((s) => s.can_manage);
  const [open, setOpen] = useState(false);
  const [chosen, setChosen] = useState<number[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [created, setCreated] = useState<{ username: string; one_time_password: string } | null>(null);

  return (
    <section aria-labelledby="instructors-heading">
      <h2 id="instructors-heading">Instructors</h2>
      {people.size === 0 ? (
        <p>No instructor is assigned in this term.</p>
      ) : (
        <div className={tableStyles.wrap}>
          <table className={tableStyles.table}>
            <caption>Instructors of sections in the term</caption>
            <thead>
              <tr>
                <th scope="col">Instructor</th>
                <th scope="col">Username</th>
                <th scope="col">Sections</th>
              </tr>
            </thead>
            <tbody>
              {[...people.entries()].map(([id, p]) => (
                <tr key={id}>
                  <th scope="row">{p.name}</th>
                  <td>{p.username}</td>
                  <td>{p.sections.join(", ")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {created && (
        <Alert tone="success" title={`${created.username} was created.`}>
          <p>One-time password (shown only now): <code>{created.one_time_password}</code></p>
          <p>Give it to the instructor; they must change it at first sign-in.</p>
        </Alert>
      )}
      {manageable.length > 0 &&
        (open ? (
          <div className={adminStyles.form}>
            <h3>Add instructor account</h3>
            {error && <Alert tone="error" title={error} />}
            <CreateInstructor
              sectionIds={chosen}
              onError={setError}
              onCreated={(c) => {
                setCreated(c);
                setOpen(false);
                setChosen([]);
                onMessage(null);
                void invalidate(SKEYS.all);
              }}
              onCancel={() => setOpen(false)}
            >
              <fieldset className={styles.choices}>
                <legend>Sections to assign</legend>
                {manageable.map((s) => (
                  <CheckboxField key={s.id} label={sectionLabel(s)} checked={chosen.includes(s.id)} onChange={(on) => setChosen((c) => (on ? [...c, s.id] : c.filter((x) => x !== s.id)))} />
                ))}
              </fieldset>
            </CreateInstructor>
          </div>
        ) : (
          <p className={styles.actions}>
            <Button
              onPress={() => {
                setCreated(null);
                setOpen(true);
              }}
            >
              Add instructor account
            </Button>
          </p>
        ))}
    </section>
  );
}

/** The progress view (UI design §8.1; AC-11.5): required sections and groups by status,
 * those not yet finalized, and courses pending assignment (AC-06.5). */
function ProgressTab({ termId }: { termId: number }) {
  const progress = useQuery({ queryKey: SKEYS.progress(termId), queryFn: () => call(api.GET("/api/v1/sections/progress", { params: { query: { term: termId } } })) });
  const [status, setStatus] = useState("");
  const [course, setCourse] = useState("");
  const all = progress.data ?? [];
  const courses = [...new Map(all.map((p) => [p.course_id, `${p.subject} ${p.course_number}`])).entries()];
  const items = all.filter((p) => (!status || p.status === status) && (!course || String(p.course_id) === course));
  const required = items.filter((p) => p.status !== "not_required");
  const notRequired = items.filter((p) => p.status === "not_required");
  const counts = Object.keys(STATUS)
    .filter((s) => s !== "not_required")
    .map((s) => [s, required.filter((p) => p.status === s).length] as const);
  const open = required.filter((p) => p.status !== "finalized");
  const label = (p: (typeof items)[number]) => `${p.subject} ${p.course_number}${p.unit_kind === "group" ? ` group "${p.label}"` : `-${p.label}`}`;
  return (
    <section aria-labelledby="progress-heading">
      <h2 id="progress-heading">Progress</h2>
      {progress.isError && <Alert tone="error" title={problemText(progress.error)} />}
      <div className={adminStyles.form}>
        <SelectField label="Status" value={status} placeholder="Any status" onChange={setStatus} options={[{ value: "", label: "Any status" }, ...Object.entries(STATUS).map(([value, label]) => ({ value, label }))]} />
        <SelectField label="Course" value={course} placeholder="Any course" onChange={setCourse} options={[{ value: "", label: "Any course" }, ...courses.map(([id, label]) => ({ value: String(id), label }))]} />
      </div>
      <dl className={adminStyles.dl}>
        {counts.map(([s, n]) => (
          <div key={s} style={{ display: "contents" }}>
            <dt>{STATUS[s]}</dt>
            <dd>{n}</dd>
          </div>
        ))}
      </dl>
      <h3>Not yet finalized ({open.length})</h3>
      {open.length === 0 ? (
        <p>Every required section is finalized.</p>
      ) : (
        <ul>
          {open.map((p) => (
            <li key={p.reporting_unit_id}>
              {p.section_id ? <Link to={`/sections/${p.section_id}`}>{label(p)}</Link> : label(p)}: {STATUS[p.status] ?? p.status}
              {p.pending_assignment && " · course pending assignment: no one can finalize it until an Administrator assigns a responsible program"}
            </li>
          ))}
        </ul>
      )}
      <h3>Not required ({notRequired.length})</h3>
      {notRequired.length === 0 ? <p>None.</p> : <ul>{notRequired.map((p) => <li key={p.reporting_unit_id}>{label(p)}</li>)}</ul>}
    </section>
  );
}
