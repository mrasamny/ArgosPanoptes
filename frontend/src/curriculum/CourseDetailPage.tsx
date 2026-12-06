import { useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { useParams } from "react-router";
import { api } from "../api/client";
import adminStyles from "../admin/admin.module.css";
import { call, ifMatch, problemText, useInvalidate, useTerms, type Term } from "../admin/data";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, Modal, SelectField, TextField, tableStyles, usePageTitle } from "../ui";
import { ChangeDialog } from "./ChangeDialog";
import styles from "./curriculum.module.css";
import { CKEYS, MEASURES, SOURCE, defaultTermId, termOptions, useCurriculumPrograms, type CourseDetail, type OutcomeItem } from "./data";
import { TermPicker } from "./TermPicker";

type Message = { tone: "success" | "error"; text: string } | null;

/** S-16 Course page (UI design §9.4): CRS-001 attributes only (AC-06.4); curriculum
 * inclusions with effective terms; the responsible program (Administrators); CLOs, editable
 * only by the owning unit (AC-08.1). */
export function CourseDetailPage() {
  const id = Number(useParams().course);
  const invalidate = useInvalidate();
  const course = useQuery({ queryKey: CKEYS.course(id), queryFn: () => call(api.GET("/api/v1/courses/{course_id}", { params: { path: { course_id: id } } })) });
  const terms = useTerms();
  const [message, setMessage] = useState<Message>(null);
  const c = course.data;
  usePageTitle(c ? `${c.subject} ${c.number}` : "Course");
  const done = (text: string) => {
    setMessage({ tone: "success", text });
    void invalidate(CKEYS.all);
  };
  const fail = (text: string) => setMessage({ tone: "error", text });

  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Curriculum", to: "/curriculum" }, { label: "Courses and CLOs", to: "/curriculum/courses" }, { label: c ? `${c.subject} ${c.number}` : "Course" }]} />
      <h1>{c ? `${c.subject} ${c.number} ${c.title}` : "Course"}</h1>
      {course.isError && <Alert tone="error" title={problemText(course.error)} />}
      {message && <Alert tone={message.tone} title={message.text} />}
      {c && (
        <>
          <Attributes key={c.version} course={c} onDone={done} onError={fail} />
          <Responsible key={`r${c.version}`} course={c} onDone={done} onError={fail} />
          <Inclusions course={c} terms={terms.data ?? []} onDone={done} onError={fail} />
          <Clos course={c} terms={terms.data ?? []} onDone={done} />
        </>
      )}
    </>
  );
}

function Attributes({ course, onDone, onError }: { course: CourseDetail; onDone: (t: string) => void; onError: (t: string) => void }) {
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({ subject: course.subject, number: course.number, title: course.title, credits: course.credits, status: course.status });
  const set = (key: keyof typeof form) => (value: string) => setForm((f) => ({ ...f, [key]: value }));

  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      await call(
        api.PATCH("/api/v1/courses/{course_id}", {
          params: { path: { course_id: course.id }, header: ifMatch(course.version) },
          body: { ...form, status: form.status as "active" | "inactive" },
        }),
      );
      setEditing(false);
      onDone("The course was saved.");
    } catch (err) {
      onError(problemText(err));
    }
  }

  return (
    <section className={adminStyles.section} aria-labelledby="attr-heading">
      <h2 id="attr-heading">Course</h2>
      {!editing ? (
        <>
          <dl className={adminStyles.dl}>
            <dt>Subject and number</dt>
            <dd>
              {course.subject} {course.number}
            </dd>
            <dt>Title</dt>
            <dd>{course.title}</dd>
            <dt>Credits</dt>
            <dd>{course.credits}</dd>
            <dt>Owning unit</dt>
            <dd>{course.owning_unit_name}</dd>
            <dt>First effective term</dt>
            <dd>{course.first_term_code}</dd>
            <dt>Status</dt>
            <dd>{course.status === "active" ? "Active" : "Inactive"}</dd>
          </dl>
          {course.can_manage && (
            <p className={styles.actions}>
              <Button variant="secondary" onPress={() => setEditing(true)}>
                Edit course
              </Button>
            </p>
          )}
        </>
      ) : (
        <Form className={adminStyles.form} onSubmit={(e) => void submit(e)} aria-label="Edit course">
          <div className={adminStyles.inline}>
            <TextField label="Subject" value={form.subject} onChange={set("subject")} isRequired />
            <TextField label="Number" value={form.number} onChange={set("number")} isRequired />
            <TextField label="Credits" value={form.credits} onChange={set("credits")} inputMode="decimal" isRequired />
          </div>
          <TextField label="Title" value={form.title} onChange={set("title")} isRequired />
          <SelectField label="Status" value={form.status} onChange={set("status")} options={[{ value: "active", label: "Active" }, { value: "inactive", label: "Inactive" }]} />
          <p className={styles.help}>The owning unit is fixed once a course is created.</p>
          <div className={styles.actions}>
            <Button type="submit">Save</Button>
            <Button variant="secondary" onPress={() => setEditing(false)}>
              Cancel
            </Button>
          </div>
        </Form>
      )}
    </section>
  );
}

/** AC-06.1, AC-06.5: Administrators set or clear the responsible program. */
function Responsible({ course, onDone, onError }: { course: CourseDetail; onDone: (t: string) => void; onError: (t: string) => void }) {
  const current = course.inclusions.find((i) => i.program_id === course.responsible_program_id);
  const [choice, setChoice] = useState(course.responsible_program_id === null ? "" : String(course.responsible_program_id));

  async function save() {
    try {
      await call(
        api.PUT("/api/v1/courses/{course_id}/responsible-program", {
          params: { path: { course_id: course.id }, header: ifMatch(course.version) },
          body: { program_id: choice ? Number(choice) : null },
        }),
      );
      onDone(choice ? "The responsible program was assigned." : "The assignment was cleared; the course is pending assignment.");
    } catch (err) {
      onError(problemText(err));
    }
  }

  return (
    <section className={adminStyles.section} aria-labelledby="resp-heading">
      <h2 id="resp-heading">Responsible program</h2>
      <p>
        {current ? (
          `${current.program_name} (${current.program_code})`
        ) : (
          <>
            <span aria-hidden="true">⚠ </span>Pending assignment. No one can finalize this course's sections until an Administrator assigns a responsible program.
          </>
        )}
      </p>
      {course.can_assign_responsible && (
        <div className={adminStyles.toolbar}>
          <SelectField
            label="Responsible program"
            value={choice}
            onChange={setChoice}
            placeholder="None (pending assignment)"
            options={course.inclusions.filter((i) => i.active).map((i) => ({ value: String(i.program_id), label: `${i.program_name} (${i.program_code})` }))}
            description="One of the programs whose curriculum includes the course now."
          />
          <Button variant="secondary" onPress={() => void save()}>
            Save assignment
          </Button>
        </div>
      )}
    </section>
  );
}

function Inclusions({ course, terms, onDone, onError }: { course: CourseDetail; terms: Term[]; onDone: (t: string) => void; onError: (t: string) => void }) {
  const programs = useCurriculumPrograms();
  const manageable = new Set(course.manageable_program_ids);
  const addable = (programs.data ?? []).filter((p) => p.can_manage && !course.inclusions.some((i) => i.program_id === p.id && i.active));
  const [form, setForm] = useState({ program: "", active: "true", requirement: "required", term: "" });
  const set = (key: keyof typeof form) => (value: string) => setForm((f) => ({ ...f, [key]: value }));
  const choices = [
    ...course.inclusions.filter((i) => manageable.has(i.program_id)).map((i) => ({ value: String(i.program_id), label: `${i.program_name} (${i.program_code})` })),
    ...addable.filter((p) => !course.inclusions.some((i) => i.program_id === p.id)).map((p) => ({ value: String(p.id), label: `${p.name} (${p.code})` })),
  ];

  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      await call(
        api.POST("/api/v1/courses/{course_id}/curriculum/{program_id}", {
          params: { path: { course_id: course.id, program_id: Number(form.program) } },
          body: { active: form.active === "true", requirement: form.requirement as "required", effective_from_term_id: Number(form.term) },
        }),
      );
      onDone(form.active === "true" ? "The curriculum inclusion was saved." : "The inclusion ends from the chosen term.");
    } catch (err) {
      onError(problemText(err));
    }
  }

  return (
    <section className={adminStyles.section} aria-labelledby="inc-heading">
      <h2 id="inc-heading">Curriculum inclusions</h2>
      {course.inclusions.length === 0 ? (
        <p>The course is in no curriculum yet.</p>
      ) : (
        <div className={tableStyles.wrap}>
          <table className={tableStyles.table}>
            <caption>Programs whose curriculum includes the course, with history</caption>
            <thead>
              <tr>
                <th scope="col">Program</th>
                <th scope="col">Now</th>
                <th scope="col">History</th>
              </tr>
            </thead>
            <tbody>
              {course.inclusions.map((i) => (
                <tr key={i.program_id}>
                  <th scope="row">
                    {i.program_name} ({i.program_code})
                  </th>
                  <td>{i.active ? (i.requirement === "required" ? "Required" : "Elective") : "Ended"}</td>
                  <td>{i.versions.map((v) => `${v.effective_from_code}: ${v.active ? v.requirement : "ended"}`).join(" → ")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {choices.length > 0 && (
        <Form className={adminStyles.form} onSubmit={(e) => void submit(e)} aria-labelledby="inc-form-heading">
          <h3 id="inc-form-heading">Include, change or end</h3>
          <div className={adminStyles.inline}>
            <SelectField label="Program" value={form.program} onChange={set("program")} placeholder="Choose a program" options={choices} isRequired />
            <SelectField label="Change" value={form.active} onChange={set("active")} options={[{ value: "true", label: "Include" }, { value: "false", label: "End inclusion" }]} />
          </div>
          <div className={adminStyles.inline}>
            {form.active === "true" && <SelectField label="Requirement" value={form.requirement} onChange={set("requirement")} options={[{ value: "required", label: "Required" }, { value: "elective", label: "Elective" }]} />}
            <SelectField label="Effective from" value={form.term} onChange={set("term")} placeholder="Choose a term" options={termOptions(terms)} isRequired />
          </div>
          {form.active === "false" && Number(form.program) === course.responsible_program_id && (
            <Alert tone="warning" title="This is the responsible program. An Administrator must assign another responsible program, or clear the assignment, before this inclusion can end." />
          )}
          <Button type="submit">Save</Button>
        </Form>
      )}
    </section>
  );
}

function Clos({ course, terms, onDone }: { course: CourseDetail; terms: Term[]; onDone: (t: string) => void }) {
  const [chosen, setChosen] = useState<number | null>(null);
  const termId = chosen ?? defaultTermId(terms);
  const clos = useQuery({
    queryKey: CKEYS.clos(course.id, termId ?? 0),
    enabled: termId !== null,
    queryFn: () => call(api.GET("/api/v1/courses/{course_id}/clos", { params: { path: { course_id: course.id }, query: { term: termId ?? 0 } } })),
  });
  const [changing, setChanging] = useState<OutcomeItem | null>(null);
  const [targeting, setTargeting] = useState<OutcomeItem | null>(null);
  const shown = (clos.data ?? []).filter((c) => c.in_effect);
  return (
    <section className={adminStyles.section} aria-labelledby="clo-heading">
      <h2 id="clo-heading">CLOs</h2>
      {!course.can_manage_clos && <p>Owned by {course.owning_unit_name}. Programs can map to these CLOs but only the owning unit changes them.</p>}
      <div className={adminStyles.toolbar}>
        <TermPicker terms={terms} value={termId} onChange={setChosen} />
      </div>
      {clos.isError && <Alert tone="error" title={problemText(clos.error)} />}
      {clos.data && shown.length === 0 && <p>No CLO is in effect for this term.</p>}
      {shown.length > 0 && (
        <div className={tableStyles.wrap}>
          <table className={tableStyles.table}>
            <caption>CLOs in effect for the selected term</caption>
            <thead>
              <tr>
                <th scope="col">Code</th>
                <th scope="col">Description</th>
                <th scope="col">Version</th>
                <th scope="col">Status</th>
                {course.can_manage_clos && (
                  <th scope="col">
                    <span className="visually-hidden">Actions</span>
                  </th>
                )}
              </tr>
            </thead>
            <tbody>
              {shown.map((c) => {
                const v = c.in_effect;
                if (!v) return null;
                return (
                  <tr key={c.id}>
                    <th scope="row">{v.code}</th>
                    <td>{v.description}</td>
                    <td>
                      {v.version_no} (from {v.effective_from_code})
                    </td>
                    <td>{v.status === "active" ? "Active" : "Discontinued"}</td>
                    {course.can_manage_clos && (
                      <td className={styles.actions}>
                        {v.status === "active" && (
                          <>
                            <Button variant="secondary" aria-label={`Change ${v.code}`} onPress={() => setChanging(c)}>
                              Change
                            </Button>
                            <Button variant="secondary" aria-label={`Target for ${v.code}`} onPress={() => setTargeting(c)}>
                              Target
                            </Button>
                          </>
                        )}
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {course.can_manage_clos && <AddClo courseId={course.id} terms={terms} onDone={onDone} />}
      {changing && (
        <ChangeDialog
          kind="clo"
          outcome={changing}
          terms={terms}
          onClose={() => setChanging(null)}
          onDone={(text) => {
            setChanging(null);
            onDone(text);
          }}
        />
      )}
      {targeting && termId !== null && <CloTarget clo={targeting} terms={terms} termId={termId} onClose={() => setTargeting(null)} onDone={(t) => {
        setTargeting(null);
        onDone(t);
      }} />}
    </section>
  );
}

function AddClo({ courseId, terms, onDone }: { courseId: number; terms: Term[]; onDone: (t: string) => void }) {
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ code: "", description: "", term: "" });
  const [error, setError] = useState<string | null>(null);
  const set = (key: keyof typeof form) => (value: string) => setForm((f) => ({ ...f, [key]: value }));

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await call(
        api.POST("/api/v1/courses/{course_id}/clos", {
          params: { path: { course_id: courseId } },
          body: { code: form.code, description: form.description, effective_from_term_id: Number(form.term) },
        }),
      );
      setOpen(false);
      onDone(`${form.code} was added.`);
      setForm({ code: "", description: "", term: "" });
    } catch (err) {
      setError(problemText(err));
    }
  }

  if (!open) {
    return (
      <p className={styles.actions}>
        <Button onPress={() => setOpen(true)}>Add CLO</Button>
      </p>
    );
  }
  return (
    <Form className={adminStyles.form} onSubmit={(e) => void submit(e)} aria-labelledby="add-clo-heading">
      <h3 id="add-clo-heading">Add CLO</h3>
      {error && <Alert tone="error" title={error} />}
      <TextField label="Code" value={form.code} onChange={set("code")} isRequired />
      <TextField label="Description" value={form.description} onChange={set("description")} isRequired />
      <SelectField label="Effective from" value={form.term} onChange={set("term")} placeholder="Choose a term" options={termOptions(terms)} isRequired />
      <div className={styles.actions}>
        <Button type="submit">Add</Button>
        <Button variant="secondary" onPress={() => setOpen(false)}>
          Cancel
        </Button>
      </div>
    </Form>
  );
}

/** AC-08.3: an optional CLO target, applying in every program that maps the CLO. */
function CloTarget({ clo, terms, termId, onClose, onDone }: { clo: OutcomeItem; terms: Term[]; termId: number; onClose: () => void; onDone: (t: string) => void }) {
  const current = useQuery({
    queryKey: ["curriculum", "clo-targets", clo.id, termId],
    queryFn: () => call(api.GET("/api/v1/clos/{clo_id}/targets", { params: { path: { clo_id: clo.id }, query: { term: termId } } })),
  });
  const [key, setKey] = useState<(typeof MEASURES)[number]["key"]>("mean_target");
  const [value, setValue] = useState("");
  const [term, setTerm] = useState(String(termId));
  const [error, setError] = useState<string | null>(null);
  const code = clo.in_effect?.code ?? "";

  async function save() {
    setError(null);
    try {
      await call(
        api.POST("/api/v1/clos/{clo_id}/targets", {
          params: { path: { clo_id: clo.id } },
          body: { key, value: value.trim() === "" ? null : value.trim(), effective_from_term_id: Number(term) },
        }),
      );
      onDone(value.trim() === "" ? `The ${code} value was cleared; the institution default applies.` : `The ${code} target was saved.`);
    } catch (err) {
      setError(problemText(err));
    }
  }

  return (
    <Modal
      title={`Target for ${code}`}
      isOpen
      onOpenChange={(open) => !open && onClose()}
      actions={
        <>
          <Button onPress={() => void save()}>Save</Button>
          <Button variant="secondary" onPress={onClose}>
            Cancel
          </Button>
        </>
      }
    >
      {error && <Alert tone="error" title={error} />}
      {current.data && (
        <ul>
          {MEASURES.map((m) => (
            <li key={m.key}>
              {m.label}: {current.data.targets[m.key].value} ({SOURCE[current.data.targets[m.key].source]})
            </li>
          ))}
        </ul>
      )}
      <p className={styles.help}>A CLO target applies in every program that maps the CLO.</p>
      <SelectField label="Measure" value={key} onChange={(v) => setKey(v as typeof key)} options={MEASURES.map((m) => ({ value: m.key, label: m.label }))} />
      <TextField label="Value" value={value} onChange={setValue} inputMode="decimal" description="Leave empty to clear it." />
      <SelectField label="Effective from" value={term} onChange={setTerm} options={termOptions(terms)} isRequired />
    </Modal>
  );
}
