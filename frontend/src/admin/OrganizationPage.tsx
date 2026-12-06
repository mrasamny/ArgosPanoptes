import { useState, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { api } from "../api/client";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, Modal, SelectField, TextField, usePageTitle } from "../ui";
import styles from "./admin.module.css";
import { KEYS, call, ifMatch, problemText, useInvalidate, usePrograms, useUnits, type OrgUnit, type Program, type Schemas } from "./data";

type Level = Schemas["ProgramCreate"]["level"];

type Message = { tone: "success" | "error"; text: string } | null;

/** S-21 Colleges, departments and programs (UI design §10.5): a two-level tree with
 * programs under their owning unit. Merging and reorganizing units are post-MVP. */
export function OrganizationPage() {
  usePageTitle("Colleges, departments and programs");
  const units = useUnits();
  const programs = usePrograms();
  const [message, setMessage] = useState<Message>(null);
  const [editing, setEditing] = useState<Program | null>(null);
  const colleges = (units.data ?? []).filter((u) => u.unit_type === "college");
  const departments = (units.data ?? []).filter((u) => u.unit_type === "department");
  const programsOf = (unit: OrgUnit) => (programs.data ?? []).filter((p) => p.owning_unit_id === unit.id);

  const programItem = (p: Program) => (
    <li key={p.id}>
      {p.name} ({p.code}) · {p.level} {p.status === "discontinued" && <strong>· Discontinued</strong>}{" "}
      <Button variant="quiet" aria-label={`Edit ${p.name}`} onPress={() => setEditing(p)}>
        Edit
      </Button>
    </li>
  );

  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Admin", to: "/admin" }, { label: "Colleges, departments and programs" }]} />
      <h1>Colleges, departments and programs</h1>
      {message && <Alert tone={message.tone} title={message.text} />}
      {(units.isError || programs.isError) && <Alert tone="error" title={problemText(units.error ?? programs.error)} />}
      <section className={styles.section} aria-labelledby="tree-heading">
        <h2 id="tree-heading">Organization</h2>
        {colleges.length === 0 ? (
          <p>No college has been added yet.</p>
        ) : (
          <ul className={styles.tree}>
            {colleges.map((c) => (
              <li key={c.id}>
                <strong>{c.name}</strong> ({c.code}){c.status === "inactive" && " · Inactive"}
                <ul>
                  {programsOf(c).map(programItem)}
                  {departments
                    .filter((d) => d.parent_id === c.id)
                    .map((d) => (
                      <li key={d.id}>
                        {d.name} ({d.code}){d.status === "inactive" && " · Inactive"}
                        {programsOf(d).length > 0 && <ul>{programsOf(d).map(programItem)}</ul>}
                      </li>
                    ))}
                </ul>
              </li>
            ))}
          </ul>
        )}
      </section>
      <AddUnit colleges={colleges} onDone={setMessage} />
      <AddProgram units={units.data ?? []} onDone={setMessage} />
      {editing && <EditProgram program={editing} onClose={() => setEditing(null)} onDone={setMessage} />}
    </>
  );
}

function AddUnit({ colleges, onDone }: { colleges: OrgUnit[]; onDone: (m: Message) => void }) {
  const invalidate = useInvalidate();
  const [type, setType] = useState("college");
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [parent, setParent] = useState("");

  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      await call(api.POST("/api/v1/org-units", { body: { unit_type: type as Schemas["OrgUnitCreate"]["unit_type"], code, name, parent_id: type === "department" ? Number(parent) : null } }));
      onDone({ tone: "success", text: `${name} was added.` });
      setCode("");
      setName("");
      await invalidate(KEYS.units);
    } catch (err) {
      onDone({ tone: "error", text: problemText(err) });
    }
  }

  return (
    <Form className={styles.form} onSubmit={(e) => void submit(e)} aria-labelledby="add-unit-heading">
      <h2 id="add-unit-heading">Add college or department</h2>
      <SelectField label="Type" value={type} onChange={setType} options={[{ value: "college", label: "College" }, { value: "department", label: "Department" }]} />
      {type === "department" && (
        <SelectField label="College" value={parent} onChange={setParent} placeholder="Choose…" isRequired options={colleges.map((c) => ({ value: String(c.id), label: c.name }))} />
      )}
      <div className={styles.inline}>
        <TextField label="Code" value={code} onChange={setCode} isRequired />
        <TextField label="Name" value={name} onChange={setName} isRequired />
      </div>
      <Button type="submit">Add</Button>
    </Form>
  );
}

function AddProgram({ units, onDone }: { units: OrgUnit[]; onDone: (m: Message) => void }) {
  const invalidate = useInvalidate();
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [level, setLevel] = useState("undergraduate");
  const [owner, setOwner] = useState("");

  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      await call(api.POST("/api/v1/programs", { body: { code, name, level: level as Level, owning_unit_id: Number(owner) } }));
      onDone({ tone: "success", text: `${name} was added.` });
      setCode("");
      setName("");
      await invalidate(KEYS.programs);
    } catch (err) {
      onDone({ tone: "error", text: problemText(err) });
    }
  }

  return (
    <Form className={styles.form} onSubmit={(e) => void submit(e)} aria-labelledby="add-program-heading">
      <h2 id="add-program-heading">Add program</h2>
      <div className={styles.inline}>
        <TextField label="Code" value={code} onChange={setCode} isRequired description="A unique identifier." />
        <TextField label="Name" value={name} onChange={setName} isRequired />
      </div>
      <div className={styles.inline}>
        <SelectField label="Level" value={level} onChange={setLevel} options={[{ value: "undergraduate", label: "Undergraduate" }, { value: "graduate", label: "Graduate" }]} />
        <SelectField label="Owning unit" value={owner} onChange={setOwner} placeholder="Choose…" isRequired options={units.map((u) => ({ value: String(u.id), label: `${u.name} (${u.unit_type})` }))} />
      </div>
      <Button type="submit">Add program</Button>
    </Form>
  );
}

function EditProgram({ program, onClose, onDone }: { program: Program; onClose: () => void; onDone: (m: Message) => void }) {
  const invalidate = useInvalidate();
  const [name, setName] = useState(program.name);
  const [code, setCode] = useState(program.code);
  const [level, setLevel] = useState(program.level);
  const [status, setStatus] = useState(program.status);

  async function save() {
    try {
      await call(
        api.PATCH("/api/v1/programs/{program_id}", {
          params: { path: { program_id: program.id }, header: ifMatch(program.version) },
          body: { name, code, level: level as Level, status: status as Schemas["ProgramUpdate"]["status"] },
        }),
      );
      onDone({ tone: "success", text: `${name} was saved.` });
    } catch (err) {
      onDone({ tone: "error", text: problemText(err) });
    } finally {
      onClose();
      await invalidate(KEYS.programs);
    }
  }

  return (
    <Modal
      title={`Edit ${program.name}`}
      isOpen
      onOpenChange={(open) => !open && onClose()}
      actions={
        <>
          <Button variant="secondary" onPress={onClose}>
            Cancel
          </Button>
          <Button onPress={() => void save()}>Save</Button>
        </>
      }
    >
      <p>Finalized reports keep the name and state recorded when they were finalized.</p>
      <TextField label="Name" value={name} onChange={setName} isRequired />
      <TextField label="Code" value={code} onChange={setCode} isRequired />
      <SelectField label="Level" value={level} onChange={setLevel} options={[{ value: "undergraduate", label: "Undergraduate" }, { value: "graduate", label: "Graduate" }]} />
      <SelectField label="Status" value={status} onChange={setStatus} options={[{ value: "active", label: "Active" }, { value: "discontinued", label: "Discontinued" }]} />
    </Modal>
  );
}
