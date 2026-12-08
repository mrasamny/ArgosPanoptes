import { type ChangeEvent, useEffect, useMemo, useState } from "react";
import { Tab, TabList, TabPanel, Tabs } from "react-aria-components";
import { Link, useParams, useSearchParams } from "react-router";
import adminStyles from "../admin/admin.module.css";
import { formatDateTime, problemText, useInvalidate } from "../admin/data";
import { STATUS } from "../sections/data";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, tableStyles, usePageTitle } from "../ui";
import styles from "./assessments.module.css";
import { CORRECTION_TEXT } from "./CorrectionDialog";
import { AKEYS, EDITABLE, FORMAT, useChecklist, useMappings, useUnit, useUnitEvidence, type Unit, type UnitEvidence } from "./data";
import type { DraftInstrument } from "./evidence";
import { REASON_LABEL } from "./evidence";
import { ManualEntry } from "./ManualEntry";
import { MappingStep } from "./MappingStep";
import { Checklist, ReviewStep, SubmitStep } from "./ReviewStep";
import { Distribution, ReviewImport } from "./ReviewImport";
import { INSTRUCTIONS, parseStandardCsv, readFile, templateCsv } from "./standardCsv";
import { useWorkflow } from "./workflow";
import { History, ReviewActions, WorkflowBanner } from "./WorkflowPanel";

type Message = { tone: "success" | "error"; text: string } | null;
type Stage = { kind: "idle" } | { kind: "manual" } | { kind: "review"; instruments: DraftInstrument[]; format: "standard_csv" | "manual" };

const STEPS = ["evidence", "mapping", "review", "submit"] as const;
type Step = (typeof STEPS)[number];

/** The section workspace (UI design §6.2 – §6.8; S-04): four steps, each a tab that can be
 * revisited in any order, with its completeness shown. One page per reporting unit: a
 * section or a section group (DB-04). The selected step is kept in the address. */
export function WorkspacePage() {
  const id = Number(useParams().unit);
  const unit = useUnit(id);
  const u = unit.data;
  usePageTitle(u ? `${u.label} evidence` : "Assessment");
  const [message, setMessage] = useState<Message>(null);
  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Assessments", to: "/assessments" }, { label: u ? u.label : "Assessment" }]} />
      <h1>{u ? `${u.label} · ${u.course_title} · ${u.term_name}` : "Assessment"}</h1>
      {unit.isError && <Alert tone="error" title={problemText(unit.error)} />}
      {message && <Alert tone={message.tone} title={message.text} />}
      {u && <Workspace unit={u} onMessage={setMessage} />}
    </>
  );
}

function Workspace({ unit, onMessage }: { unit: Unit; onMessage: (m: Message) => void }) {
  const [params, setParams] = useSearchParams();
  const requested = params.get("step");
  const step: Step = STEPS.includes(requested as Step) ? (requested as Step) : "evidence";
  const go = (next: string) => setParams(next === "evidence" ? {} : { step: next }, { replace: true });
  const evidence = useUnitEvidence(unit.id);
  const mappings = useMappings(unit.id);
  const checklist = useChecklist(unit.id);
  const workflow = useWorkflow(unit.id);
  const notify = (tone: "success" | "error", text: string) => {
    onMessage({ tone, text });
    window.scrollTo({ top: 0 });
  };
  const instruments = evidence.data?.instruments.length ?? 0;
  const mapped = mappings.data?.instruments.filter((i) => i.components.some((c) => c.clo_ids.length > 0)).length ?? 0;
  const warnings = checklist.data?.filter((i) => i.severity !== "information").length ?? 0;
  const status: Record<Step, string> = {
    evidence: instruments === 0 ? "nothing yet" : `${instruments} ${instruments === 1 ? "instrument" : "instruments"}`,
    mapping: mappings.data ? `${mapped} of ${mappings.data.instruments.length} mapped` : "",
    review: "preliminary",
    submit: warnings === 0 ? "no warnings" : `${warnings} to check`,
  };
  const label: Record<Step, string> = { evidence: "1 Evidence", mapping: "2 Mapping", review: "3 Review", submit: "4 Submit" };
  const invalidate = useInvalidate();
  const [stage, setStage] = useState<Stage>({ kind: "idle" });
  const [fileError, setFileError] = useState<string[] | null>(null);
  const editable = unit.can_import && EDITABLE.has(unit.status);
  const canMap = unit.can_map && EDITABLE.has(unit.status);
  // The template is built in the browser; it holds only synthetic examples.
  const template = useMemo(() => URL.createObjectURL(new Blob([templateCsv()], { type: "text/csv" })), []);
  useEffect(() => () => URL.revokeObjectURL(template), [template]);

  // Releasing the working model drops every reference to the scores (AC-13.11).
  const close = () => {
    setStage({ kind: "idle" });
    setFileError(null);
  };

  async function choose(e: ChangeEvent<HTMLInputElement>) {
    onMessage(null);
    setFileError(null);
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    const read = await readFile(file);
    if ("error" in read) return setFileError([read.error]);
    const parsed = parseStandardCsv(read.text);
    if (parsed.errors.length) return setFileError(parsed.errors);
    setStage({ kind: "review", instruments: parsed.instruments, format: "standard_csv" });
  }

  async function saved(text: string) {
    close();
    onMessage({ tone: "success", text });
    window.scrollTo({ top: 0 });
    await invalidate(AKEYS.all);
  }

  const step1 = (
      <section className={adminStyles.section} aria-labelledby="evidence-heading">
        <h2 id="evidence-heading">1 Evidence</h2>
        {editable && (
          <>
            <Alert tone="info" title="Your file is read on this computer only.">
              Student names, IDs and individual scores are never sent to or stored on the server. Only anonymous counts of scores are saved.
            </Alert>
            {stage.kind === "idle" && (
              <div className={styles.ways}>
                <div>
                  <h3>Standardized file</h3>
                  <p>
                    <a href={template} download="argos-evidence-template.csv">
                      Download the template (CSV)
                    </a>
                  </p>
                  <details>
                    <summary>How to fill in the template</summary>
                    <ul>
                      {INSTRUCTIONS.map((t) => (
                        <li key={t}>{t}</li>
                      ))}
                    </ul>
                  </details>
                  <p>
                    <label htmlFor="evidence-file">Choose a CSV file</label> <input id="evidence-file" type="file" accept=".csv,text/csv" onChange={(e) => void choose(e)} />
                  </p>
                  {fileError && (
                    <Alert tone="error" title="The file was not accepted. Nothing was sent.">
                      <ul>
                        {fileError.map((e) => (
                          <li key={e}>{e}</li>
                        ))}
                      </ul>
                    </Alert>
                  )}
                </div>
                <div>
                  <h3>Enter scores by hand</h3>
                  <p>For one instrument at a time: individual scores or a table of scores and counts.</p>
                  <Button variant="secondary" onPress={() => setStage({ kind: "manual" })}>
                    Enter scores by hand
                  </Button>
                </div>
                <div>
                  <h3>Canvas exports</h3>
                  <p className={styles.note}>Canvas gradebook, quiz and rubric exports are supported once each format is confirmed. Until then, use the standardized file.</p>
                </div>
              </div>
            )}
            {stage.kind === "manual" && <ManualEntry onCancel={close} onReady={(instruments) => setStage({ kind: "review", instruments, format: "manual" })} />}
            {stage.kind === "review" && (
              <ReviewImport unitId={unit.id} unitLabel={unit.label} instruments={stage.instruments} format={stage.format} onCancel={close} onSaved={(t) => void saved(t)} />
            )}
          </>
        )}
        {evidence.isError && <Alert tone="error" title={problemText(evidence.error)} />}
        {evidence.data && <Saved evidence={evidence.data} />}
      </section>
  );

  return (
    <>
      <section className={adminStyles.section} aria-labelledby="unit-heading">
        <h2 id="unit-heading" className="visually-hidden">
          About this section
        </h2>
        <dl className={adminStyles.dl}>
          <dt>Status</dt>
          <dd>{STATUS[unit.status] ?? unit.status}</dd>
          <dt>Instructors</dt>
          <dd>{unit.instructors.map((i) => i.display_name).join(", ") || "—"}</dd>
          {workflow.data?.assignee && (
            <>
              <dt>Reassigned to</dt>
              <dd>{workflow.data.assignee}</dd>
            </>
          )}
          <dt>Term</dt>
          <dd>{unit.term_name}</dd>
        </dl>
        {unit.pending_assignment && (
          <Alert tone="info" title="This section can be submitted, but it cannot be finalized until an Administrator assigns a responsible program." />
        )}
        {workflow.data && <WorkflowBanner state={workflow.data} />}
        <CorrectionState unit={unit} />
      </section>
      {workflow.data && <ReviewActions unitId={unit.id} label={unit.label} state={workflow.data} onNotify={notify} />}

      <Tabs selectedKey={step} onSelectionChange={(k) => go(String(k))} className={styles.tabs}>
        <TabList aria-label="Assessment steps" className={styles.tabList}>
          {STEPS.map((k) => (
            <Tab key={k} id={k} className={styles.tab}>
              <span className={styles.tabName}>{label[k]}</span>
              <span className={styles.tabStatus}>{status[k]}</span>
            </Tab>
          ))}
        </TabList>
        <TabPanel id="evidence">
          {step1}
          <Checklist unitId={unit.id} step="evidence" />
        </TabPanel>
        <TabPanel id="mapping">
          <section className={adminStyles.section} aria-labelledby="mapping-heading">
            <h2 id="mapping-heading">2 Mapping</h2>
            <p>Map each instrument to the CLOs it measures. Changes are saved as you make them.</p>
            <Checklist unitId={unit.id} step="mapping" />
            <MappingStep unitId={unit.id} editable={canMap} />
          </section>
        </TabPanel>
        <TabPanel id="review">
          <section className={adminStyles.section} aria-labelledby="review-step-heading">
            <h2 id="review-step-heading">3 Review (preliminary)</h2>
            <ReviewStep unitId={unit.id} active={step === "review"} />
          </section>
        </TabPanel>
        <TabPanel id="submit">
          <section className={adminStyles.section} aria-labelledby="submit-heading">
            <h2 id="submit-heading">4 Submit</h2>
            <SubmitStep unitId={unit.id} label={unit.label} state={workflow.data} onGo={go} onNotify={notify} />
          </section>
        </TabPanel>
      </Tabs>
      {workflow.data && <History state={workflow.data} />}
      <p>
        <Link to="/assessments">Back to your assessments</Link>
      </p>
    </>
  );
}

function Saved({ evidence }: { evidence: UnitEvidence }) {
  const d = evidence.declaration;
  // Instruments outlive a BR-R08 purge (they hold no values); only those with saved evidence
  // are listed.
  const instruments = evidence.instruments.filter((i) => i.components.some((c) => c.datasets.length > 0));
  return (
    <>
      <h3>Saved evidence</h3>
      {instruments.length === 0 && evidence.withheld.length === 0 && <p>No evidence has been added yet.</p>}
      {d && (
        <p>
          Eligible students: {d.eligible_count} (declared by {d.declared_by}, {new Date(d.declared_at).toLocaleDateString()})
        </p>
      )}
      {evidence.withheld.map((w) => (
        <Alert key={w.id} tone="info" title={w.reason === "fewer_than_5" ? "Evidence withheld (fewer than 5 students)." : "Evidence removed after a correction (fewer than 5 students)."}>
          Instruments: {w.instrument_names.join(", ")}. Recorded by {w.recorded_by} on {new Date(w.recorded_at).toLocaleDateString()}.
        </Alert>
      ))}
      {instruments.map((i) => (
        <section key={i.id} aria-labelledby={`instrument-${i.id}`} className={styles.instrument}>
          <h4 id={`instrument-${i.id}`}>{i.name}</h4>
          <p className={styles.note}>
            {i.instrument_type} · {i.evidence_type === "direct" ? "direct evidence" : "indirect evidence (does not count toward attainment)"}
            {i.group_graded ? " · group-graded" : ""}
            {i.assessment_date ? ` · ${i.assessment_date}` : ""}
          </p>
          <div className={tableStyles.wrap}>
            <table className={tableStyles.table}>
              <caption>{i.name}: saved components</caption>
              <thead>
                <tr>
                  <th scope="col">Component</th>
                  <th scope="col">Level</th>
                  <th scope="col">Administration</th>
                  <th scope="col">Valid observations</th>
                  <th scope="col">Excluded</th>
                  <th scope="col">Maximum</th>
                  <th scope="col">Saved</th>
                  <th scope="col">Distribution (0 – 5)</th>
                </tr>
              </thead>
              <tbody>
                {i.components.flatMap((c) =>
                  c.datasets.map((ds) => (
                    <tr key={ds.dataset_id}>
                      <th scope="row">{c.title}</th>
                      <td>{c.level === "total" ? "Total" : "Item"}</td>
                      <td>{ds.administration_no}</td>
                      <td>
                        {ds.n}
                        {ds.n === 0 && " (no valid scores; it cannot be calculated)"}
                      </td>
                      <td>{ds.exclusions.map((e) => `${e.count} ${REASON_LABEL[e.reason] ?? e.reason}`).join(", ") || "—"}</td>
                      <td>
                        {ds.max_score}
                        {ds.min_score !== "0" && ` (minimum ${ds.min_score})`}
                      </td>
                      <td>
                        {new Date(ds.saved_at).toLocaleDateString()} · {FORMAT[ds.file_format] ?? ds.file_format} · version {ds.version_no}
                      </td>
                      <td>
                        {ds.distribution.length > 0 && (
                          <details>
                            <summary>{ds.distribution.length} values</summary>
                            <Distribution rows={ds.distribution} caption={`${c.title}: normalized scores`} />
                          </details>
                        )}
                      </td>
                    </tr>
                  )),
                )}
              </tbody>
            </table>
          </div>
        </section>
      ))}
    </>
  );
}

/** A correction that removes the section's evidence, as the server reports it (UI design
 * §7.5): held until it is recorded, then the withheld state. */
function CorrectionState({ unit }: { unit: Unit }) {
  const state = unit.correction.state;
  if (!state) return null;
  const shown = CORRECTION_TEXT[state];
  if (!shown) return null;
  const when = state === "recorded" ? unit.correction.recorded_at : unit.correction.requested_at;
  return (
    <Alert tone={state === "recorded" ? "info" : "warning"} title={shown.title}>
      {shown.text}
      {when ? ` (${state === "recorded" ? "recorded" : "requested"} ${formatDateTime(when)})` : ""}
    </Alert>
  );
}
