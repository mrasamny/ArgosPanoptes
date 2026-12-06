import { useQuery } from "@tanstack/react-query";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { Link, useSearchParams } from "react-router";
import { api } from "../api/client";
import adminStyles from "../admin/admin.module.css";
import { KEYS, call, problemText, useInvalidate, type Term } from "../admin/data";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, CheckboxField, SelectField, TextField, tableStyles, usePageTitle } from "../ui";
import { ChangeDialog } from "./ChangeDialog";
import styles from "./curriculum.module.css";
import { CKEYS, MEASURES, SOURCE, termOptions, type OutcomeItem } from "./data";
import { TermPicker } from "./TermPicker";
import { useProgramContext } from "./useProgram";

type Message = { tone: "success" | "error"; text: string } | null;

const TABS = [
  { key: "plos", label: "PLOs" },
  { key: "targets", label: "Targets" },
  { key: "categories", label: "Performance categories" },
  { key: "expected", label: "Expected evidence" },
] as const;
type Tab = (typeof TABS)[number]["key"];

/** S-14 Program curriculum (UI design §9.1): PLOs, targets, performance categories and
 * expected evidence, each "in effect for" a chosen term. */
export function ProgramPage() {
  const ctx = useProgramContext();
  const [params] = useSearchParams();
  const tab = (TABS.find((t) => t.key === params.get("tab"))?.key ?? "plos") as Tab;
  const name = ctx.program ? `${ctx.program.name} (${ctx.program.code})` : "Program";
  usePageTitle(`${TABS.find((t) => t.key === tab)?.label} — ${name}`);
  const [message, setMessage] = useState<Message>(null);
  const canManage = ctx.program?.can_manage ?? false;
  // A new section, and the result of a change, are shown from the top of the page, where
  // the message is; nothing is left partly under the sticky header (SC 2.4.11, SC 2.5.8).
  const firstTab = useRef(tab);
  useEffect(() => {
    if (tab !== firstTab.current) toTop();
  }, [tab]);
  const showMessage = (m: Message) => {
    setMessage(m);
    if (m) toTop();
  };

  if (ctx.programs.isSuccess && !ctx.program) {
    return <Alert tone="error" title="This program is not in your scope." />;
  }
  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Curriculum", to: "/curriculum" }, { label: name }]} />
      <h1>{name}</h1>
      <p>
        {ctx.program?.owning_unit_name} · <Link to={`/curriculum/programs/${ctx.programId}/map`}>CLO→PLO map and gap analysis</Link>
        {!canManage && " · read only"}
      </p>
      <nav aria-label="Program sections">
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
        <TermPicker terms={ctx.terms} value={ctx.termId} onChange={ctx.setTermId} />
      </div>
      {message && <Alert tone={message.tone} title={message.text} />}
      {ctx.termId !== null && tab === "plos" && <PlosTab programId={ctx.programId} termId={ctx.termId} terms={ctx.terms} canManage={canManage} onMessage={showMessage} />}
      {ctx.termId !== null && tab === "targets" && <TargetsTab programId={ctx.programId} termId={ctx.termId} terms={ctx.terms} canManage={canManage} onMessage={showMessage} />}
      {ctx.termId !== null && tab === "categories" && <CategoriesTab programId={ctx.programId} termId={ctx.termId} terms={ctx.terms} canManage={canManage} onMessage={showMessage} />}
      {ctx.termId !== null && tab === "expected" && <ExpectedTab programId={ctx.programId} termId={ctx.termId} terms={ctx.terms} canManage={canManage} onMessage={showMessage} />}
    </>
  );
}

function toTop() {
  if (typeof window.scrollTo === "function" && !navigator.userAgent.includes("jsdom")) window.scrollTo(0, 0);
}

interface TabProps {
  programId: number;
  termId: number;
  terms: Term[];
  canManage: boolean;
  onMessage: (m: Message) => void;
}

function usePlos(programId: number, termId: number) {
  return useQuery({
    queryKey: CKEYS.plos(programId, termId),
    queryFn: () => call(api.GET("/api/v1/programs/{program_id}/plos", { params: { path: { program_id: programId }, query: { term: termId } } })),
  });
}

function useMap(programId: number, termId: number) {
  return useQuery({
    queryKey: CKEYS.map(programId, termId),
    queryFn: () => call(api.GET("/api/v1/programs/{program_id}/map", { params: { path: { program_id: programId }, query: { term: termId } } })),
  });
}

// --- PLOs ---------------------------------------------------------------------------------

function PlosTab({ programId, termId, terms, canManage, onMessage }: TabProps) {
  const plos = usePlos(programId, termId);
  const map = useMap(programId, termId);
  const invalidate = useInvalidate();
  const [changing, setChanging] = useState<OutcomeItem | null>(null);
  const shown = (plos.data ?? []).filter((p) => p.in_effect);
  const frameworkCodes = (ploId: number) =>
    (map.data?.outcome_mappings ?? [])
      .filter((m) => m.plo_id === ploId)
      .map((m) => `${m.framework_name} ${m.outcome_code}`)
      .join(", ");

  return (
    <section aria-labelledby="plos-heading">
      <h2 id="plos-heading">PLOs</h2>
      {plos.isError && <Alert tone="error" title={problemText(plos.error)} />}
      {plos.data && shown.length === 0 && <p>No PLO is in effect for this term.</p>}
      {shown.length > 0 && (
        <div className={tableStyles.wrap}>
          <table className={tableStyles.table}>
            <caption>PLOs in effect for the selected term</caption>
            <thead>
              <tr>
                <th scope="col">Code</th>
                <th scope="col">Title</th>
                <th scope="col">Framework</th>
                <th scope="col">Version</th>
                <th scope="col">Status</th>
                {canManage && (
                  <th scope="col">
                    <span className="visually-hidden">Actions</span>
                  </th>
                )}
              </tr>
            </thead>
            <tbody>
              {shown.map((p) => {
                const v = p.in_effect;
                if (!v) return null;
                return (
                  <tr key={p.id}>
                    <td>{v.code}</td>
                    <th scope="row">{v.title}</th>
                    <td>{frameworkCodes(p.id) || "—"}</td>
                    <td>
                      {v.version_no} (from {v.effective_from_code})
                    </td>
                    <td>{v.status === "active" ? "Active" : "Discontinued"}</td>
                    {canManage && (
                      <td>
                        {v.status === "active" && (
                          <Button variant="secondary" aria-label={`Change ${v.code}`} onPress={() => setChanging(p)}>
                            Change
                          </Button>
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
      {changing && (
        <ChangeDialog
          kind="plo"
          outcome={changing}
          terms={terms}
          onClose={() => setChanging(null)}
          onDone={(text) => {
            setChanging(null);
            onMessage({ tone: "success", text });
            void invalidate(CKEYS.all);
          }}
        />
      )}
      {canManage && (
        <>
          <AddPlo programId={programId} terms={terms} onMessage={onMessage} />
          <AdoptOutcomes programId={programId} terms={terms} onMessage={onMessage} />
          <OutcomeMappingForm programId={programId} terms={terms} plos={shown} termId={termId} onMessage={onMessage} />
        </>
      )}
    </section>
  );
}

function AddPlo({ programId, terms, onMessage }: { programId: number; terms: Term[]; onMessage: (m: Message) => void }) {
  const invalidate = useInvalidate();
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ code: "", title: "", description: "", term: "" });
  const [error, setError] = useState<string | null>(null);
  const set = (key: keyof typeof form) => (value: string) => setForm((f) => ({ ...f, [key]: value }));

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await call(
        api.POST("/api/v1/programs/{program_id}/plos", {
          params: { path: { program_id: programId } },
          body: { code: form.code, title: form.title, description: form.description, effective_from_term_id: Number(form.term) },
        }),
      );
      setOpen(false);
      setForm({ code: "", title: "", description: "", term: "" });
      onMessage({ tone: "success", text: `${form.code} was added.` });
      await invalidate(CKEYS.all);
    } catch (err) {
      setError(problemText(err));
    }
  }

  if (!open) {
    return (
      <p className={styles.actions}>
        <Button onPress={() => setOpen(true)}>Add PLO</Button>
      </p>
    );
  }
  return (
    <Form className={adminStyles.form} onSubmit={(e) => void submit(e)} aria-labelledby="add-plo-heading">
      <h3 id="add-plo-heading">Add PLO</h3>
      {error && <Alert tone="error" title={error} />}
      <TextField label="Code" value={form.code} onChange={set("code")} isRequired />
      <TextField label="Title" value={form.title} onChange={set("title")} isRequired />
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

/** AC-09.2: pick a framework version; the outcomes are listed with checkboxes; adopting
 * creates the PLOs and their 1:1 mappings from the framework text, with no typing. */
function AdoptOutcomes({ programId, terms, onMessage }: { programId: number; terms: Term[]; onMessage: (m: Message) => void }) {
  const invalidate = useInvalidate();
  const tree = useQuery({ queryKey: KEYS.frameworks, queryFn: () => call(api.GET("/api/v1/frameworks")) });
  const [open, setOpen] = useState(false);
  const [versionId, setVersionId] = useState("");
  const [chosen, setChosen] = useState<number[]>([]);
  const [term, setTerm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const versions = (tree.data ?? []).flatMap((a) => a.frameworks.flatMap((f) => f.versions.map((v) => ({ ...v, label: `${a.name} · ${f.name} · ${v.label}` }))));
  const version = versions.find((v) => String(v.id) === versionId);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const r = await call(
        api.POST("/api/v1/programs/{program_id}/plos/adopt", {
          params: { path: { program_id: programId } },
          body: { outcome_ids: chosen, effective_from_term_id: Number(term) },
        }),
      );
      setOpen(false);
      setChosen([]);
      onMessage({ tone: "success", text: `${r.plo_ids.length} PLO${r.plo_ids.length === 1 ? " was" : "s were"} created from the framework outcomes.` });
      await invalidate(CKEYS.all);
    } catch (err) {
      setError(problemText(err));
    }
  }

  if (!open) {
    return (
      <p className={styles.actions}>
        <Button variant="secondary" onPress={() => setOpen(true)}>
          Adopt framework outcomes…
        </Button>
      </p>
    );
  }
  return (
    <Form className={adminStyles.form} onSubmit={(e) => void submit(e)} aria-labelledby="adopt-heading">
      <h3 id="adopt-heading">Adopt framework outcomes</h3>
      <p className={styles.help}>Each outcome becomes a PLO with the framework's code and text, mapped 1:1 to the outcome.</p>
      {error && <Alert tone="error" title={error} />}
      <SelectField
        label="Framework version"
        value={versionId}
        onChange={(v) => {
          setVersionId(v);
          setChosen([]);
        }}
        placeholder="Choose a version"
        options={versions.map((v) => ({ value: String(v.id), label: v.label }))}
        isRequired
      />
      {version && (
        <fieldset className={styles.choices}>
          <legend>Outcomes to adopt</legend>
          {version.outcomes.map((o) => (
            <CheckboxField
              key={o.id}
              label={`${o.code}: ${o.text}`}
              checked={chosen.includes(o.id)}
              onChange={(on) => setChosen((c) => (on ? [...c, o.id] : c.filter((x) => x !== o.id)))}
            />
          ))}
        </fieldset>
      )}
      <SelectField label="Effective from" value={term} onChange={setTerm} placeholder="Choose a term" options={termOptions(terms)} isRequired />
      <div className={styles.actions}>
        <Button type="submit" isDisabled={chosen.length === 0}>
          Adopt {chosen.length || ""} outcome{chosen.length === 1 ? "" : "s"}
        </Button>
        <Button variant="secondary" onPress={() => setOpen(false)}>
          Cancel
        </Button>
      </div>
    </Form>
  );
}

/** AC-09.4: a PLO maps to several framework outcomes and an outcome to several PLOs. */
function OutcomeMappingForm({ programId, terms, plos, termId, onMessage }: { programId: number; terms: Term[]; plos: OutcomeItem[]; termId: number; onMessage: (m: Message) => void }) {
  const invalidate = useInvalidate();
  const tree = useQuery({ queryKey: KEYS.frameworks, queryFn: () => call(api.GET("/api/v1/frameworks")) });
  const [plo, setPlo] = useState("");
  const [outcome, setOutcome] = useState("");
  const [active, setActive] = useState("true");
  const [term, setTerm] = useState(String(termId));
  const outcomes = (tree.data ?? []).flatMap((a) => a.frameworks.flatMap((f) => f.versions.flatMap((v) => v.outcomes.map((o) => ({ value: String(o.id), label: `${f.name} ${v.label} · ${o.code}` })))));

  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      await call(
        api.POST("/api/v1/programs/{program_id}/outcome-mappings", {
          params: { path: { program_id: programId } },
          body: { plo_id: Number(plo), outcome_id: Number(outcome), active: active === "true", effective_from_term_id: Number(term) },
        }),
      );
      onMessage({ tone: "success", text: active === "true" ? "The PLO was mapped to the framework outcome." : "The mapping was ended." });
      await invalidate(CKEYS.all);
    } catch (err) {
      onMessage({ tone: "error", text: problemText(err) });
    }
  }

  return (
    <Form className={adminStyles.form} onSubmit={(e) => void submit(e)} aria-labelledby="outcome-map-heading">
      <h3 id="outcome-map-heading">Map a PLO to a framework outcome</h3>
      <div className={adminStyles.inline}>
        <SelectField label="PLO" value={plo} onChange={setPlo} placeholder="Choose a PLO" options={plos.map((p) => ({ value: String(p.id), label: p.in_effect?.code ?? String(p.id) }))} isRequired />
        <SelectField label="Framework outcome" value={outcome} onChange={setOutcome} placeholder="Choose an outcome" options={outcomes} isRequired />
      </div>
      <div className={adminStyles.inline}>
        <SelectField label="Change" value={active} onChange={setActive} options={[{ value: "true", label: "Map" }, { value: "false", label: "End mapping" }]} />
        <SelectField label="Effective from" value={term} onChange={setTerm} options={termOptions(terms)} isRequired />
      </div>
      <Button type="submit">Save mapping</Button>
    </Form>
  );
}

// --- Targets (BR-R11; AC-07.3, AC-07.5) ---------------------------------------------------

function TargetsTab({ programId, termId, terms, canManage, onMessage }: TabProps) {
  const invalidate = useInvalidate();
  const targets = useQuery({
    queryKey: CKEYS.targets(programId, termId),
    queryFn: () => call(api.GET("/api/v1/programs/{program_id}/targets", { params: { path: { program_id: programId }, query: { term: termId } } })),
  });
  const plos = usePlos(programId, termId);
  const codes = new Map((plos.data ?? []).map((p) => [p.id, p.in_effect?.code ?? (p.versions.at(-1)?.code ?? String(p.id))]));
  const [scope, setScope] = useState("program");
  const [key, setKey] = useState<(typeof MEASURES)[number]["key"]>("mean_target");
  const [value, setValue] = useState("");
  const [term, setTerm] = useState(String(termId));

  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      await call(
        api.POST("/api/v1/programs/{program_id}/targets", {
          params: { path: { program_id: programId } },
          body: { key, value: value.trim() === "" ? null : value.trim(), effective_from_term_id: Number(term), plo_id: scope === "program" ? null : Number(scope) },
        }),
      );
      onMessage({
        tone: "success",
        text: value.trim() === "" ? "The value was cleared; the next level now applies." : "The target was saved.",
      });
      await invalidate(CKEYS.all);
    } catch (err) {
      onMessage({ tone: "error", text: problemText(err) });
    }
  }

  const rows = targets.data ? [{ label: "Program", targets: targets.data.program }, ...targets.data.plos.filter((p) => codes.has(p.plo_id)).map((p) => ({ label: codes.get(p.plo_id) ?? "", targets: p.targets }))] : [];
  return (
    <section aria-labelledby="targets-heading">
      <h2 id="targets-heading">Targets</h2>
      <p>Each measure resolves separately: this outcome's value, else the program's, else the institution default. Clearing a value falls back to the next level.</p>
      {targets.isError && <Alert tone="error" title={problemText(targets.error)} />}
      {rows.length > 0 && (
        <div className={tableStyles.wrap}>
          <table className={tableStyles.table}>
            <caption>Targets in effect for the selected term</caption>
            <thead>
              <tr>
                <th scope="col">Applies to</th>
                {MEASURES.map((m) => (
                  <th key={m.key} scope="col">
                    {m.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.label}>
                  <th scope="row">{r.label}</th>
                  {MEASURES.map((m) => (
                    <td key={m.key}>
                      {r.targets[m.key].value}
                      <span className={styles.flag}>{SOURCE[r.targets[m.key].source]}</span>
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {canManage && (
        <Form className={adminStyles.form} onSubmit={(e) => void submit(e)} aria-labelledby="target-form-heading">
          <h3 id="target-form-heading">Set or clear a target</h3>
          <div className={adminStyles.inline}>
            <SelectField label="Applies to" value={scope} onChange={setScope} options={[{ value: "program", label: "Program" }, ...[...codes].map(([id, code]) => ({ value: String(id), label: code }))]} />
            <SelectField label="Measure" value={key} onChange={(v) => setKey(v as typeof key)} options={MEASURES.map((m) => ({ value: m.key, label: m.label }))} />
          </div>
          <div className={adminStyles.inline}>
            <TextField label="Value" value={value} onChange={setValue} inputMode="decimal" description="Leave empty to clear it." />
            <SelectField label="Effective from" value={term} onChange={setTerm} options={termOptions(terms)} isRequired />
          </div>
          <p className={styles.help}>A change takes effect from the chosen term. Results already finalized are not affected.</p>
          <Button type="submit">Save target</Button>
        </Form>
      )}
    </section>
  );
}

// --- Performance categories (MR-44) --------------------------------------------------------

function CategoriesTab({ programId, termId, terms, canManage, onMessage }: TabProps) {
  const invalidate = useInvalidate();
  const current = useQuery({
    queryKey: CKEYS.categories(programId, termId),
    queryFn: () => call(api.GET("/api/v1/programs/{program_id}/categories", { params: { path: { program_id: programId }, query: { term: termId } } })),
  });
  const cats = current.data?.categories ?? [];
  return (
    <section aria-labelledby="cats-heading">
      <h2 id="cats-heading">Performance categories</h2>
      {current.isError && <Alert tone="error" title={problemText(current.error)} />}
      {current.data && (
        <>
          <p>{current.data.version_no === null ? "The initial set (MR-44); this program has not changed it for this term." : `Version ${current.data.version_no}, from ${current.data.effective_from_code}.`}</p>
          <ul className={styles.bands} aria-label="Categories, highest first">
            {[...cats].reverse().map((c, i, all) => {
              const upper = i === 0 ? null : (all[i - 1]?.lower_bound ?? null);
              return (
                <li key={c.label}>
                  <strong>{c.label}</strong>
                  <span>{upper === null ? `${c.lower_bound} to 5.00` : `${c.lower_bound} to below ${upper}`}</span>
                </li>
              );
            })}
          </ul>
          {canManage && <CategoryEditor key={`${programId}-${termId}-${current.data.version_no}`} programId={programId} terms={terms} termId={termId} initial={cats} onSaved={(text) => {
            onMessage({ tone: "success", text });
            void invalidate(CKEYS.all);
          }} onError={(text) => onMessage({ tone: "error", text })} />}
        </>
      )}
    </section>
  );
}

function CategoryEditor({ programId, terms, termId, initial, onSaved, onError }: { programId: number; terms: Term[]; termId: number; initial: { label: string; lower_bound: string }[]; onSaved: (t: string) => void; onError: (t: string) => void }) {
  const [rows, setRows] = useState(initial.map((c) => ({ ...c })));
  const [term, setTerm] = useState(String(termId));
  const sorted = [...rows].sort((a, b) => Number(a.lower_bound) - Number(b.lower_bound));
  const problems: string[] = [];
  if (sorted.length < 2) problems.push("Use at least two categories.");
  if (sorted.length && Number(sorted[0]?.lower_bound) !== 0) problems.push("The lowest category must start at 0.");
  if (new Set(sorted.map((r) => r.lower_bound.trim())).size !== sorted.length) problems.push("Each category needs a different lower bound.");
  if (sorted.some((r) => Number(r.lower_bound) < 0 || Number(r.lower_bound) >= 5 || r.lower_bound.trim() === "" || Number.isNaN(Number(r.lower_bound)))) problems.push("Lower bounds are numbers from 0 to below 5.");

  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      await call(
        api.POST("/api/v1/programs/{program_id}/categories", {
          params: { path: { program_id: programId } },
          body: { effective_from_term_id: Number(term), categories: rows.map((r) => ({ label: r.label, lower_bound: r.lower_bound })) },
        }),
      );
      onSaved("The performance categories were saved.");
    } catch (err) {
      onError(problemText(err));
    }
  }

  return (
    <Form className={adminStyles.form} onSubmit={(e) => void submit(e)} aria-labelledby="cat-editor-heading">
      <h3 id="cat-editor-heading">Change the categories</h3>
      <p className={styles.help}>Contiguous bands on the 0 – 5 scale, each from its lower bound up to the next; the highest includes 5.00.</p>
      {rows.map((r, i) => (
        <div key={i} className={adminStyles.inline}>
          <TextField label={`Category ${i + 1} label`} value={r.label} onChange={(v) => setRows((all) => all.map((x, j) => (j === i ? { ...x, label: v } : x)))} isRequired />
          <TextField label={`Category ${i + 1} lower bound`} value={r.lower_bound} inputMode="decimal" onChange={(v) => setRows((all) => all.map((x, j) => (j === i ? { ...x, lower_bound: v } : x)))} isRequired />
          <Button variant="secondary" aria-label={`Remove category ${i + 1}`} onPress={() => setRows((all) => all.filter((_, j) => j !== i))}>
            Remove
          </Button>
        </div>
      ))}
      <p className={styles.actions}>
        <Button variant="secondary" onPress={() => setRows((all) => [...all, { label: "", lower_bound: "" }])}>
          Add category
        </Button>
      </p>
      {problems.length > 0 && (
        <Alert tone="warning" title="Check the categories" live="polite">
          <ul>
            {problems.map((p) => (
              <li key={p}>{p}</li>
            ))}
          </ul>
        </Alert>
      )}
      <SelectField label="Effective from" value={term} onChange={setTerm} options={termOptions(terms)} isRequired />
      <Button type="submit" isDisabled={problems.length > 0}>
        Save categories
      </Button>
    </Form>
  );
}

// --- Expected evidence (AC-10.4) -----------------------------------------------------------

function ExpectedTab({ programId, termId, canManage, onMessage }: TabProps) {
  const invalidate = useInvalidate();
  const map = useMap(programId, termId);
  const periods = useQuery({ queryKey: KEYS.periods, queryFn: () => call(api.GET("/api/v1/periods")) });
  const [scope, setScope] = useState("term");
  const scopeKey = scope === "term" ? `t${termId}` : `p${scope}`;
  const expected = useQuery({
    queryKey: CKEYS.expected(programId, scopeKey),
    queryFn: () =>
      call(
        api.GET("/api/v1/programs/{program_id}/expected-evidence", {
          params: { path: { program_id: programId }, query: scope === "term" ? { term: termId } : { period: Number(scope) } },
        }),
      ),
  });
  return (
    <section aria-labelledby="expected-heading">
      <h2 id="expected-heading">Expected evidence</h2>
      <p>Designate the CLOs expected to produce evidence for a term or a period. Coverage reports use this designation.</p>
      <div className={adminStyles.toolbar}>
        <SelectField
          label="Designation for"
          value={scope}
          onChange={setScope}
          options={[{ value: "term", label: "The selected term" }, ...(periods.data ?? []).map((p) => ({ value: String(p.id), label: `Period: ${p.name}` }))]}
        />
      </div>
      {map.data && expected.data && (
        <ExpectedEditor
          key={`${scopeKey}-${expected.data.clo_ids.join(",")}`}
          map={map.data}
          initial={expected.data.clo_ids}
          canManage={canManage}
          onSave={async (ids) => {
            try {
              const r = await call(
                api.PUT("/api/v1/programs/{program_id}/expected-evidence", {
                  params: { path: { program_id: programId } },
                  body: { term_id: scope === "term" ? termId : null, period_id: scope === "term" ? null : Number(scope), clo_ids: ids },
                }),
              );
              onMessage({ tone: "success", text: `Expected evidence saved: ${r.added.length} added, ${r.removed.length} removed.` });
              await invalidate(CKEYS.all);
            } catch (err) {
              onMessage({ tone: "error", text: problemText(err) });
            }
          }}
        />
      )}
    </section>
  );
}

function ExpectedEditor({ map, initial, canManage, onSave }: { map: NonNullable<ReturnType<typeof useMap>["data"]>; initial: number[]; canManage: boolean; onSave: (ids: number[]) => Promise<void> }) {
  const [chosen, setChosen] = useState<number[]>(initial);
  const course = new Map(map.courses.map((c) => [c.id, `${c.subject} ${c.number}`]));
  if (map.clos.length === 0) return <p>No CLO of a course in the curriculum is in effect for this term.</p>;
  return (
    <Form
      onSubmit={(e) => {
        e.preventDefault();
        void onSave(chosen);
      }}
      aria-label="Expected evidence"
    >
      <fieldset className={styles.choices}>
        <legend>CLOs expected to produce evidence</legend>
        {map.clos.map((c) => (
          <CheckboxField
            key={c.id}
            label={`${course.get(c.course_id)} ${c.code}`}
            description={c.description}
            checked={chosen.includes(c.id)}
            isDisabled={!canManage}
            onChange={(on) => setChosen((x) => (on ? [...x, c.id] : x.filter((y) => y !== c.id)))}
          />
        ))}
      </fieldset>
      {canManage && <Button type="submit">Save expected evidence</Button>}
    </Form>
  );
}
