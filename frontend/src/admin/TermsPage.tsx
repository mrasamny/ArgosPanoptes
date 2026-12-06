import { useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { api } from "../api/client";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, CheckboxField, SelectField, TextField, tableStyles, usePageTitle } from "../ui";
import styles from "./admin.module.css";
import { KEYS, call, ifMatch, problemText, useInvalidate, useTerms, type Term } from "./data";

const STATUS = { planned: "Planned", active: "Active", closed: "Closed" } as const;
const ACTIONS: Record<string, { action: "activate" | "close" | "reopen"; label: string }[]> = {
  planned: [{ action: "activate", label: "Activate" }],
  active: [{ action: "close", label: "Close" }],
  closed: [{ action: "reopen", label: "Reopen" }],
};

/** S-20 Terms, sessions and periods (UI design §10.4). Order is by sequence, never by
 * date or code (BR-R06); sessions sit under their term and cannot have sessions. A term's
 * sequence is editable only while it is planned (AC-05.4; REV-031 I2-002). */
export function TermsPage() {
  usePageTitle("Terms, sessions and periods");
  const terms = useTerms();
  const invalidate = useInvalidate();
  const [message, setMessage] = useState<{ tone: "success" | "error"; text: string } | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const editing = terms.data?.find((t) => t.id === editingId);

  async function transition(term: Term, action: "activate" | "close" | "reopen") {
    setMessage(null);
    try {
      await call(api.POST("/api/v1/terms/{term_id}/status", { params: { path: { term_id: term.id }, header: ifMatch(term.version) }, body: { action } }));
      setMessage({ tone: "success", text: `${term.name} is now ${action === "close" ? "closed" : "active"}.` });
    } catch (err) {
      setMessage({ tone: "error", text: problemText(err) });
    } finally {
      await invalidate(KEYS.terms);
    }
  }

  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Admin", to: "/admin" }, { label: "Terms, sessions and periods" }]} />
      <h1>Terms, sessions and periods</h1>
      {message && <Alert tone={message.tone} title={message.text} />}
      {editing ? (
        <EditTerm
          key={`${editing.id}-${editing.version}`}
          term={editing}
          onDone={(text) => {
            setEditingId(null);
            setMessage({ tone: "success", text });
          }}
          onError={(text) => setMessage({ tone: "error", text })}
          onCancel={() => setEditingId(null)}
        />
      ) : (
        <AddTerm terms={terms.data ?? []} onDone={(text) => setMessage({ tone: "success", text })} />
      )}
      {terms.isError && <Alert tone="error" title={problemText(terms.error)} />}
      {terms.data && (
        <div className={tableStyles.wrap}>
          <table className={tableStyles.table}>
            <caption>Terms in sequence order</caption>
            <thead>
              <tr>
                <th scope="col">Seq</th>
                <th scope="col">Code</th>
                <th scope="col">Name</th>
                <th scope="col">Year</th>
                <th scope="col">Dates</th>
                <th scope="col">Deadline</th>
                <th scope="col">Status</th>
                <th scope="col">
                  <span className="visually-hidden">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {terms.data.map((t) => {
                const session = t.parent_term_id !== null && t.parent_term_id !== undefined;
                return (
                  <tr key={t.id}>
                    <td>{session ? <span className={tableStyles.muted}>({t.effective_sequence})</span> : t.sequence}</td>
                    <td className={session ? tableStyles.indent : undefined}>{t.code}</td>
                    <th scope="row" className={session ? tableStyles.indent : undefined}>
                      {t.name}
                      {session && <span className="visually-hidden"> (session)</span>}
                    </th>
                    <td>{session ? "(session)" : t.academic_year}</td>
                    <td>
                      {t.start_date} – {t.end_date}
                    </td>
                    <td>{t.submission_deadline ?? "—"}</td>
                    <td>{STATUS[t.status as keyof typeof STATUS] ?? t.status}</td>
                    <td>
                      <Button
                        variant="secondary"
                        aria-label={`Edit ${t.name}`}
                        onPress={() => {
                          setMessage(null);
                          setEditingId(t.id);
                        }}
                      >
                        Edit
                      </Button>{" "}
                      {ACTIONS[t.status]?.map((a) => (
                        <Button key={a.action} variant="secondary" aria-label={`${a.label} ${t.name}`} onPress={() => void transition(t, a.action)}>
                          {a.label}
                        </Button>
                      ))}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      <Periods terms={terms.data ?? []} />
    </>
  );
}

function AddTerm({ terms, onDone }: { terms: Term[]; onDone: (text: string) => void }) {
  const invalidate = useInvalidate();
  const [open, setOpen] = useState(false);
  const [parent, setParent] = useState("");
  const [form, setForm] = useState({ code: "", name: "", term_type: "fall", academic_year: "", start_date: "", end_date: "", sequence: "", submission_deadline: "" });
  const [error, setError] = useState<string | null>(null);
  const set = (key: keyof typeof form) => (value: string) => setForm((f) => ({ ...f, [key]: value }));
  const parents = terms.filter((t) => t.parent_term_id === null || t.parent_term_id === undefined);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const created = await call(
        api.POST("/api/v1/terms", {
          body: {
            parent_term_id: parent ? Number(parent) : null,
            code: form.code,
            name: form.name,
            term_type: (parent ? "session" : form.term_type) as "session",
            academic_year: form.academic_year,
            start_date: form.start_date,
            end_date: form.end_date,
            sequence: parent ? null : Number(form.sequence),
            submission_deadline: form.submission_deadline || null,
          },
        }),
      );
      setOpen(false);
      onDone(`${created.name} was added${parent ? ` as a session (sequence ${created.effective_sequence}, from its term)` : ""}.`);
      await invalidate(KEYS.terms);
    } catch (err) {
      setError(problemText(err));
    }
  }

  if (!open) {
    return (
      <p>
        <Button onPress={() => setOpen(true)}>Add term or session</Button>
      </p>
    );
  }
  return (
    <Form className={styles.form} onSubmit={(e) => void submit(e)} aria-labelledby="add-term-heading">
      <h2 id="add-term-heading">Add term or session</h2>
      {error && <Alert tone="error" title={error} />}
      <SelectField
        label="Session of"
        value={parent}
        onChange={setParent}
        placeholder="None: this is a term"
        options={parents.map((t) => ({ value: String(t.id), label: `${t.name} (${t.code})` }))}
        description="A session uses its term's sequence and the versions in effect for it."
      />
      <div className={styles.inline}>
        <TextField label="Code" value={form.code} onChange={set("code")} isRequired />
        <TextField label="Name" value={form.name} onChange={set("name")} isRequired />
      </div>
      {!parent && (
        <div className={styles.inline}>
          <SelectField label="Type" value={form.term_type} onChange={set("term_type")} options={["fall", "spring", "summer", "winter"].map((v) => ({ value: v, label: v.charAt(0).toUpperCase() + v.slice(1) }))} />
          <TextField label="Sequence" inputMode="numeric" value={form.sequence} onChange={set("sequence")} isRequired description="Orders terms in time. Editable only while planned." />
        </div>
      )}
      <TextField label="Academic year" value={form.academic_year} onChange={set("academic_year")} description="Two consecutive years, for example 2025-2026." isRequired />
      <div className={styles.inline}>
        <TextField label="Start date" type="date" value={form.start_date} onChange={set("start_date")} isRequired />
        <TextField label="End date" type="date" value={form.end_date} onChange={set("end_date")} isRequired />
        <TextField label="Submission deadline" type="date" value={form.submission_deadline} onChange={set("submission_deadline")} />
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

function EditTerm({ term, onDone, onError, onCancel }: { term: Term; onDone: (text: string) => void; onError: (text: string) => void; onCancel: () => void }) {
  const invalidate = useInvalidate();
  const session = term.parent_term_id !== null && term.parent_term_id !== undefined;
  const planned = term.status === "planned";
  const [form, setForm] = useState({
    code: term.code,
    name: term.name,
    academic_year: term.academic_year,
    start_date: term.start_date,
    end_date: term.end_date,
    sequence: term.sequence === null || term.sequence === undefined ? "" : String(term.sequence),
    submission_deadline: term.submission_deadline ?? "",
  });
  const set = (key: keyof typeof form) => (value: string) => setForm((f) => ({ ...f, [key]: value }));

  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      const saved = await call(
        api.PATCH("/api/v1/terms/{term_id}", {
          params: { path: { term_id: term.id }, header: ifMatch(term.version) },
          body: {
            code: form.code,
            name: form.name,
            academic_year: form.academic_year,
            start_date: form.start_date,
            end_date: form.end_date,
            submission_deadline: form.submission_deadline || null,
            ...(session || !planned ? {} : { sequence: Number(form.sequence) }),
          },
        }),
      );
      onDone(`${saved.name} was saved.`);
    } catch (err) {
      onError(problemText(err));
    } finally {
      await invalidate(KEYS.terms);
    }
  }

  const headingId = `edit-term-${term.id}`;
  return (
    <Form className={styles.form} onSubmit={(e) => void submit(e)} aria-labelledby={headingId}>
      <h2 id={headingId}>Edit {term.name}</h2>
      <div className={styles.inline}>
        <TextField label="Code" value={form.code} onChange={set("code")} isRequired />
        <TextField label="Name" value={form.name} onChange={set("name")} isRequired />
      </div>
      {!session &&
        (planned ? (
          <TextField label="Sequence" inputMode="numeric" value={form.sequence} onChange={set("sequence")} isRequired description="Orders terms in time. Editable only while planned." />
        ) : (
          <p>
            Sequence {term.sequence} is fixed because the term is {STATUS[term.status as keyof typeof STATUS]?.toLowerCase() ?? term.status}.
          </p>
        ))}
      <TextField label="Academic year" value={form.academic_year} onChange={set("academic_year")} description="Two consecutive years, for example 2025-2026." isRequired />
      <div className={styles.inline}>
        <TextField label="Start date" type="date" value={form.start_date} onChange={set("start_date")} isRequired />
        <TextField label="End date" type="date" value={form.end_date} onChange={set("end_date")} isRequired />
        <TextField label="Submission deadline" type="date" value={form.submission_deadline} onChange={set("submission_deadline")} />
      </div>
      <div className={styles.actions}>
        <Button type="submit">Save</Button>
        <Button variant="secondary" onPress={onCancel}>
          Cancel
        </Button>
      </div>
    </Form>
  );
}

function Periods({ terms }: { terms: Term[] }) {
  const invalidate = useInvalidate();
  const periods = useQuery({ queryKey: KEYS.periods, queryFn: () => call(api.GET("/api/v1/periods")) });
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [chosen, setChosen] = useState<number[]>([]);
  const [message, setMessage] = useState<{ tone: "success" | "error"; text: string } | null>(null);
  const byId = new Map(terms.map((t) => [t.id, t]));

  async function submit(e: FormEvent) {
    e.preventDefault();
    setMessage(null);
    try {
      await call(api.POST("/api/v1/periods", { body: { code, name, term_ids: chosen } }));
      setMessage({ tone: "success", text: `${name} was added.` });
      setCode("");
      setName("");
      setChosen([]);
      await invalidate(KEYS.periods);
    } catch (err) {
      setMessage({ tone: "error", text: problemText(err) });
    }
  }

  return (
    <section className={styles.section} aria-labelledby="periods-heading">
      <h2 id="periods-heading">Periods</h2>
      <p>A period lists its terms and sessions explicitly, so "including sessions" and "without sessions" are different periods.</p>
      {periods.data && periods.data.length > 0 && (
        <ul>
          {periods.data.map((p) => (
            <li key={p.id}>
              <strong>{p.name}</strong> ({p.code}) = {p.term_ids.map((id) => byId.get(id)?.code ?? id).join(", ")}
            </li>
          ))}
        </ul>
      )}
      {message && <Alert tone={message.tone} title={message.text} />}
      <Form className={styles.form} onSubmit={(e) => void submit(e)} aria-labelledby="add-period-heading">
        <h3 id="add-period-heading">Add period</h3>
        <div className={styles.inline}>
          <TextField label="Code" value={code} onChange={setCode} isRequired />
          <TextField label="Name" value={name} onChange={setName} isRequired />
        </div>
        <fieldset>
          <legend>Terms and sessions in the period</legend>
          {terms.map((t) => (
            <CheckboxField
              key={t.id}
              label={`${t.parent_term_id ? "↳ " : ""}${t.name} (${t.code})`}
              checked={chosen.includes(t.id)}
              onChange={(on) => setChosen((c) => (on ? [...c, t.id] : c.filter((x) => x !== t.id)))}
            />
          ))}
        </fieldset>
        <Button type="submit" isDisabled={chosen.length === 0}>
          Add period
        </Button>
      </Form>
    </section>
  );
}
