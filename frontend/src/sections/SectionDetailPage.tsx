import { useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { Link, useParams } from "react-router";
import { api } from "../api/client";
import adminStyles from "../admin/admin.module.css";
import { call, ifMatch, problemText, useInvalidate } from "../admin/data";
import styles from "../curriculum/curriculum.module.css";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, Modal, TextField, tableStyles, usePageTitle } from "../ui";
import { InstructorDialog } from "./InstructorDialog";
import { SKEYS, STATUS, sectionLabel, type Section } from "./data";

type Message = { tone: "success" | "error"; text: string } | null;

/** A section (UI design §10.1): details (AC-11.1, AC-11.7), instructors (AC-01.2),
 * "assessment not required" (AC-11.4) and the versions it is bound to (AC-11.6). */
export function SectionDetailPage() {
  const id = Number(useParams().section);
  const invalidate = useInvalidate();
  const section = useQuery({ queryKey: SKEYS.one(id), queryFn: () => call(api.GET("/api/v1/sections/{section_id}", { params: { path: { section_id: id } } })) });
  const [message, setMessage] = useState<Message>(null);
  const s = section.data;
  usePageTitle(s ? sectionLabel(s) : "Section");
  const done = (text: string) => {
    setMessage({ tone: "success", text });
    void invalidate(SKEYS.all);
  };
  const fail = (text: string) => setMessage({ tone: "error", text });
  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Sections", to: "/sections" }, { label: s ? sectionLabel(s) : "Section" }]} />
      <h1>{s ? `${sectionLabel(s)} ${s.course_title}` : "Section"}</h1>
      {section.isError && <Alert tone="error" title={problemText(section.error)} />}
      {message && <Alert tone={message.tone} title={message.text} />}
      {s && (
        <>
          <Details key={s.version} section={s} onDone={done} onError={fail} />
          <Instructors section={s} onDone={done} onError={fail} />
          <Required key={`${s.status}`} section={s} onDone={done} onError={fail} />
          <Versions sectionId={s.id} />
        </>
      )}
    </>
  );
}

function Details({ section, onDone, onError }: { section: Section; onDone: (t: string) => void; onError: (t: string) => void }) {
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({ section_number: section.section_number, crn: section.crn ?? "", canvas: section.canvas_section_id ?? "" });
  const set = (key: keyof typeof form) => (value: string) => setForm((f) => ({ ...f, [key]: value }));

  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      await call(
        api.PATCH("/api/v1/sections/{section_id}", {
          params: { path: { section_id: section.id }, header: ifMatch(section.version) },
          body: { section_number: form.section_number, crn: form.crn.trim() || null, canvas_section_id: form.canvas.trim() || null },
        }),
      );
      setEditing(false);
      onDone("The section was saved.");
    } catch (err) {
      onError(problemText(err));
    }
  }

  return (
    <section className={adminStyles.section} aria-labelledby="details-heading">
      <h2 id="details-heading">Section</h2>
      {!editing ? (
        <>
          <dl className={adminStyles.dl}>
            <dt>Course</dt>
            <dd>
              {section.subject} {section.course_number} {section.course_title}
            </dd>
            <dt>Term</dt>
            <dd>{section.term_code}</dd>
            <dt>Section number</dt>
            <dd>{section.section_number}</dd>
            <dt>CRN</dt>
            <dd>{section.crn ?? "—"}</dd>
            <dt>Canvas section ID</dt>
            <dd>{section.canvas_section_id ?? "—"}</dd>
            <dt>Group</dt>
            <dd>{section.group_label ?? "—"}</dd>
            <dt>Assessment</dt>
            <dd>
              {STATUS[section.status] ?? section.status}
              {section.pending_assignment && " · the course is pending assignment of a responsible program"}
            </dd>
          </dl>
          {section.can_manage && (
            <p className={styles.actions}>
              <Button variant="secondary" onPress={() => setEditing(true)}>
                Edit section
              </Button>
            </p>
          )}
          {section.can_view_evidence && (
            <p>
              <Link to={`/assessments/${section.reporting_unit_id}`}>Open the section's evidence</Link>
            </p>
          )}
        </>
      ) : (
        <Form className={adminStyles.form} onSubmit={(e) => void submit(e)} aria-label="Edit section">
          <TextField label="Section number" value={form.section_number} onChange={set("section_number")} isRequired />
          <TextField label="CRN" value={form.crn} onChange={set("crn")} />
          <TextField label="Canvas section ID" value={form.canvas} onChange={set("canvas")} />
          <p className={styles.help}>The course and term are fixed once the section exists.</p>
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

function Instructors({ section, onDone, onError }: { section: Section; onDone: (t: string) => void; onError: (t: string) => void }) {
  const [assigning, setAssigning] = useState(false);

  async function remove(userId: number, name: string) {
    try {
      await call(api.DELETE("/api/v1/sections/{section_id}/instructors/{user_id}", { params: { path: { section_id: section.id, user_id: userId } } }));
      onDone(`${name} is no longer assigned to this section.`);
    } catch (err) {
      onError(problemText(err));
    }
  }

  return (
    <section className={adminStyles.section} aria-labelledby="inst-heading">
      <h2 id="inst-heading">Instructors</h2>
      {section.instructors.length === 0 ? (
        <p>
          <span aria-hidden="true">⚠ </span>No instructor is assigned.
        </p>
      ) : (
        <ul>
          {section.instructors.map((i) => (
            <li key={i.id} className={styles.actions}>
              <span>
                {i.display_name} ({i.username})
              </span>
              {section.can_manage && (
                <Button variant="secondary" aria-label={`Remove ${i.display_name}`} onPress={() => void remove(i.id, i.display_name)}>
                  Remove
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
      {section.can_manage && (
        <p className={styles.actions}>
          <Button onPress={() => setAssigning(true)}>Assign instructor</Button>
        </p>
      )}
      {assigning && (
        <InstructorDialog
          sectionId={section.id}
          sectionName={sectionLabel(section)}
          onClose={() => setAssigning(false)}
          onDone={(text) => {
            setAssigning(false);
            onDone(text);
          }}
        />
      )}
    </section>
  );
}

/** AC-11.4: "assessment not required" removes the section from completion monitoring. */
function Required({ section, onDone, onError }: { section: Section; onDone: (t: string) => void; onError: (t: string) => void }) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  const notRequired = section.status === "not_required";
  const changeable = notRequired || section.status === "not_started" || section.status === "in_progress";
  if (!section.can_manage || !changeable) {
    return notRequired ? (
      <section className={adminStyles.section} aria-labelledby="req-heading">
        <h2 id="req-heading">Assessment</h2>
        <p>Not required: {section.status_reason}</p>
      </section>
    ) : null;
  }

  async function save(required: boolean) {
    try {
      await call(api.POST("/api/v1/sections/{section_id}/required", { params: { path: { section_id: section.id } }, body: { required, reason: required ? null : reason } }));
      setOpen(false);
      onDone(required ? "The section's assessment is required again." : "The section's assessment is marked not required.");
    } catch (err) {
      onError(problemText(err));
    }
  }

  return (
    <section className={adminStyles.section} aria-labelledby="req-heading">
      <h2 id="req-heading">Assessment</h2>
      {notRequired ? (
        <>
          <p>Not required: {section.status_reason}</p>
          <Button variant="secondary" onPress={() => void save(true)}>
            Make it required again
          </Button>
        </>
      ) : (
        <Button variant="secondary" onPress={() => setOpen(true)}>
          Mark assessment not required
        </Button>
      )}
      {open && (
        <Modal
          title="Mark this section's assessment not required"
          isOpen
          onOpenChange={(o) => !o && setOpen(false)}
          actions={
            <>
              <Button onPress={() => void save(false)} isDisabled={!reason.trim()}>
                Mark not required
              </Button>
              <Button variant="secondary" onPress={() => setOpen(false)}>
                Cancel
              </Button>
            </>
          }
        >
          <p>The section leaves completion monitoring. You can make it required again while nothing has been submitted.</p>
          <TextField label="Reason" value={reason} onChange={setReason} isRequired description="Do not include student names or other student information." />
        </Modal>
      )}
    </section>
  );
}

/** AC-11.6: the CLO and mapping versions in effect at the section's term. */
function Versions({ sectionId }: { sectionId: number }) {
  const versions = useQuery({ queryKey: SKEYS.versions(sectionId), queryFn: () => call(api.GET("/api/v1/sections/{section_id}/versions", { params: { path: { section_id: sectionId } } })) });
  const v = versions.data;
  return (
    <section className={adminStyles.section} aria-labelledby="ver-heading">
      <h2 id="ver-heading">CLOs and mappings for this term</h2>
      <p className={styles.help}>The versions in effect at the section's term, and the mappings that apply to it then: each program listed includes the course in its curriculum for this term. When the section is finalized, it keeps these versions.</p>
      {v && v.clos.length === 0 && <p>The course has no CLO in effect for this term.</p>}
      {v && v.clos.length > 0 && (
        <div className={tableStyles.wrap}>
          <table className={tableStyles.table}>
            <caption>CLOs and the PLOs they map to</caption>
            <thead>
              <tr>
                <th scope="col">CLO</th>
                <th scope="col">Version</th>
                <th scope="col">Mapped to</th>
              </tr>
            </thead>
            <tbody>
              {v.clos.map((c) => (
                <tr key={c.clo_id}>
                  <th scope="row">
                    {c.code}: {c.description}
                  </th>
                  <td>
                    {c.version_no} (from {c.effective_from_code})
                  </td>
                  <td>
                    {v.mappings
                      .filter((m) => m.clo_id === c.clo_id)
                      .map((m) => `${m.program_code} ${m.plo_code}${m.confirmation === "needs_confirmation" ? " (needs confirmation; does not count until confirmed)" : ""}`)
                      .join(", ") || "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
