import { useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { api } from "../api/client";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, SelectField, TextField, usePageTitle } from "../ui";
import styles from "./admin.module.css";
import { KEYS, call, problemText, useInvalidate, useTerms, type Agency } from "./data";

type Message = { tone: "success" | "error"; text: string } | null;

/** S-22 Frameworks (UI design §10.6): agency → framework → version, with its outcomes
 * and effective period (AC-09.1). */
export function FrameworksPage() {
  usePageTitle("Frameworks");
  const tree = useQuery({ queryKey: KEYS.frameworks, queryFn: () => call(api.GET("/api/v1/frameworks")) });
  const [message, setMessage] = useState<Message>(null);
  const agencies = tree.data ?? [];

  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Admin", to: "/admin" }, { label: "Frameworks" }]} />
      <h1>Frameworks</h1>
      {message && <Alert tone={message.tone} title={message.text} />}
      {tree.isError && <Alert tone="error" title={problemText(tree.error)} />}
      <section className={styles.section} aria-labelledby="fw-heading">
        <h2 id="fw-heading">Recorded frameworks</h2>
        {agencies.length === 0 ? (
          <p>No agency has been recorded yet.</p>
        ) : (
          <ul className={styles.tree}>
            {agencies.map((a) => (
              <li key={a.id}>
                <strong>{a.name}</strong>
                <ul>
                  {a.frameworks.map((f) => (
                    <li key={f.id}>
                      {f.name}
                      <ul>
                        {f.versions.map((v) => (
                          <li key={v.id}>
                            Version {v.label} · effective from {v.effective_from_code}
                            {v.effective_to_code ? ` to ${v.effective_to_code}` : ""}
                            <ol>
                              {v.outcomes.map((o) => (
                                <li key={o.id} value={Number.isNaN(Number(o.code)) ? undefined : Number(o.code)}>
                                  <strong>{o.code}.</strong> {o.text}
                                  {o.adopted && " (adopted as a PLO)"}
                                </li>
                              ))}
                            </ol>
                          </li>
                        ))}
                      </ul>
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </ul>
        )}
      </section>
      <AddAgency onDone={setMessage} />
      <AddFramework agencies={agencies} onDone={setMessage} />
      <AddVersion agencies={agencies} onDone={setMessage} />
    </>
  );
}

function AddAgency({ onDone }: { onDone: (m: Message) => void }) {
  const invalidate = useInvalidate();
  const [name, setName] = useState("");
  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      await call(api.POST("/api/v1/frameworks/agencies", { body: { name } }));
      onDone({ tone: "success", text: `${name} was added.` });
      setName("");
      await invalidate(KEYS.frameworks);
    } catch (err) {
      onDone({ tone: "error", text: problemText(err) });
    }
  }
  return (
    <Form className={styles.form} onSubmit={(e) => void submit(e)} aria-labelledby="add-agency-heading">
      <h2 id="add-agency-heading">Add agency</h2>
      <TextField label="Agency name" value={name} onChange={setName} isRequired />
      <Button type="submit">Add agency</Button>
    </Form>
  );
}

function AddFramework({ agencies, onDone }: { agencies: Agency[]; onDone: (m: Message) => void }) {
  const invalidate = useInvalidate();
  const [agency, setAgency] = useState("");
  const [name, setName] = useState("");
  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      await call(api.POST("/api/v1/frameworks", { body: { agency_id: Number(agency), name } }));
      onDone({ tone: "success", text: `${name} was added.` });
      setName("");
      await invalidate(KEYS.frameworks);
    } catch (err) {
      onDone({ tone: "error", text: problemText(err) });
    }
  }
  return (
    <Form className={styles.form} onSubmit={(e) => void submit(e)} aria-labelledby="add-framework-heading">
      <h2 id="add-framework-heading">Add framework</h2>
      <SelectField label="Agency" value={agency} onChange={setAgency} placeholder="Choose…" isRequired options={agencies.map((a) => ({ value: String(a.id), label: a.name }))} />
      <TextField label="Framework name" value={name} onChange={setName} isRequired />
      <Button type="submit">Add framework</Button>
    </Form>
  );
}

function AddVersion({ agencies, onDone }: { agencies: Agency[]; onDone: (m: Message) => void }) {
  const invalidate = useInvalidate();
  const terms = useTerms();
  const [framework, setFramework] = useState("");
  const [label, setLabel] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [outcomes, setOutcomes] = useState([{ code: "1", text: "" }]);
  const frameworks = agencies.flatMap((a) => a.frameworks.map((f) => ({ value: String(f.id), label: `${a.name} — ${f.name}` })));
  const termOptions = (terms.data ?? []).filter((t) => !t.parent_term_id).map((t) => ({ value: String(t.id), label: `${t.name} (${t.code})` }));

  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      await call(
        api.POST("/api/v1/frameworks/{framework_id}/versions", {
          params: { path: { framework_id: Number(framework) } },
          body: { label, effective_from_term_id: Number(from), effective_to_term_id: to ? Number(to) : null, outcomes: outcomes.filter((o) => o.code || o.text) },
        }),
      );
      onDone({ tone: "success", text: `Version ${label} was added.` });
      setLabel("");
      setOutcomes([{ code: "1", text: "" }]);
      await invalidate(KEYS.frameworks);
    } catch (err) {
      onDone({ tone: "error", text: problemText(err) });
    }
  }

  return (
    <Form className={styles.form} onSubmit={(e) => void submit(e)} aria-labelledby="add-version-heading">
      <h2 id="add-version-heading">Add framework version</h2>
      <SelectField label="Framework" value={framework} onChange={setFramework} placeholder="Choose…" isRequired options={frameworks} />
      <TextField label="Version label" value={label} onChange={setLabel} isRequired />
      <div className={styles.inline}>
        <SelectField label="Effective from" value={from} onChange={setFrom} placeholder="Choose…" isRequired options={termOptions} />
        <SelectField label="Effective to (optional)" value={to} onChange={setTo} placeholder="Open-ended" options={termOptions} />
      </div>
      <fieldset>
        <legend>Outcomes</legend>
        {outcomes.map((o, i) => (
          <div key={i} className={styles.inline}>
            <TextField label={`Outcome ${i + 1} code`} value={o.code} onChange={(v) => setOutcomes((all) => all.map((x, j) => (j === i ? { ...x, code: v } : x)))} isRequired />
            <TextField label={`Outcome ${i + 1} text`} value={o.text} onChange={(v) => setOutcomes((all) => all.map((x, j) => (j === i ? { ...x, text: v } : x)))} isRequired />
          </div>
        ))}
        <Button variant="secondary" onPress={() => setOutcomes((all) => [...all, { code: String(all.length + 1), text: "" }])}>
          Add another outcome
        </Button>
      </fieldset>
      <p>
        <Button type="submit">Add version</Button>
      </p>
    </Form>
  );
}
