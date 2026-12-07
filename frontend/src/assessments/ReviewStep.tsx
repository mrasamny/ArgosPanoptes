import { problemText } from "../admin/data";
import { Alert, tableStyles } from "../ui";
import styles from "./assessments.module.css";
import { STATUS_TEXT, useChecklist, useSectionPreview, type ChecklistItem, type CloResult } from "./data";
import type { WorkflowState } from "./workflow";
import { SubmitForm } from "./WorkflowPanel";

/** Step 3 — Review: preliminary CLO results from the same engine as official results
 * (UI design §6.7; AC-20.1). Every value is labelled preliminary. */
export function ReviewStep({ unitId, active }: { unitId: number; active: boolean }) {
  const preview = useSectionPreview(unitId, active);
  return (
    <>
      <Alert tone="info" title="Preliminary: these results are not official until the assessment is finalized." />
      {preview.isError && <Alert tone="error" title={problemText(preview.error)} />}
      {preview.data?.clos.length === 0 && <p>This course has no active CLOs for this term.</p>}
      {preview.data?.clos.map((c) => (
        <CloCard key={c.clo_id} clo={c} />
      ))}
    </>
  );
}

function CloCard({ clo }: { clo: CloResult }) {
  const id = `clo-result-${clo.clo_id}`;
  const t = clo.targets;
  return (
    <section aria-labelledby={id} className={styles.instrument}>
      <h3 id={id}>
        {clo.code} <span className={styles.note}>{clo.description}</span>
      </h3>
      {clo.attainment_display === null ? (
        <p>{STATUS_TEXT[clo.status] ?? clo.status}.</p>
      ) : (
        <>
          <p>
            <strong>Preliminary attainment {clo.attainment_display} of 5</strong>
            {t && (
              <>
                {" · "}target {t.mean_target} {t.mean_met ? "met" : "not met"}
                {" · "}
                {t.at_or_above_share} of observations at or above {t.observation_threshold} (target {t.percentage_target}%) {t.percentage_met ? "met" : "not met"}
              </>
            )}
          </p>
          <p className={styles.note}>
            {clo.n} observations from {clo.contribution.length} {clo.contribution.length === 1 ? "instrument" : "instruments"} (observations are scores, not students)
            {clo.low_n && " · few observations: interpret with care"}
          </p>
          <div className={tableStyles.wrap}>
            <table className={tableStyles.table}>
              <caption>{clo.code}: preliminary contribution by instrument</caption>
              <thead>
                <tr>
                  <th scope="col">Instrument</th>
                  <th scope="col">Mode</th>
                  <th scope="col">Mapped components</th>
                  <th scope="col">Observations</th>
                  <th scope="col">Share</th>
                </tr>
              </thead>
              <tbody>
                {clo.contribution.map((i) => (
                  <tr key={i.instrument}>
                    <th scope="row">
                      {i.instrument}
                      {i.group_graded && " (group-graded)"}
                    </th>
                    <td>{i.selection_mode === "items" ? "Questions or criteria" : "Total score"}</td>
                    <td>{i.components}</td>
                    <td>{i.n}</td>
                    <td>
                      {i.share}
                      {i.warning && " (a large share of this result)"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <details>
            <summary>{clo.code}: preliminary distribution</summary>
            <div className={tableStyles.wrap}>
              <table className={tableStyles.table}>
                <caption>{clo.code}: preliminary normalized scores (0 – 5)</caption>
                <thead>
                  <tr>
                    <th scope="col">Score</th>
                    <th scope="col">Observations</th>
                  </tr>
                </thead>
                <tbody>
                  {clo.distribution.map((d) => (
                    <tr key={d.value}>
                      <td>{d.value}</td>
                      <td>{d.count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {clo.statistics && (
              <p className={styles.note}>
                Median {clo.statistics.median} · quartiles {clo.statistics.q1} – {clo.statistics.q3} · standard deviation {clo.statistics.sd} · range {clo.statistics.minimum} – {clo.statistics.maximum}
              </p>
            )}
          </details>
        </>
      )}
    </section>
  );
}

const SEVERITY: Record<string, { tone: "error" | "warning" | "info"; label: string }> = {
  blocking: { tone: "error", label: "Must be fixed before submitting" },
  warning: { tone: "warning", label: "Warning" },
  information: { tone: "info", label: "Information" },
};

/** The validation checklist (UI design §6.6): one step's items, or all of them. */
export function Checklist({ unitId, step, onGo }: { unitId: number; step?: string; onGo?: (step: string) => void }) {
  const checklist = useChecklist(unitId);
  const items = (checklist.data ?? []).filter((i) => !step || i.step === step);
  if (checklist.isError) return <Alert tone="error" title={problemText(checklist.error)} />;
  if (!checklist.data) return null;
  if (items.length === 0) return step ? null : <p>Nothing to check: no warnings.</p>;
  return (
    <ul className={styles.checklist} aria-label={step ? "Checks for this step" : "Checklist"}>
      {items.map((i: ChecklistItem) => (
        <li key={`${i.code}-${i.message}`} className={styles[i.severity]}>
          <span className="visually-hidden">{SEVERITY[i.severity]?.label ?? i.severity}: </span>
          {i.message}
          {onGo && (
            <>
              {" "}
              <button type="button" className={styles.link} onClick={() => onGo(i.step)}>
                Go to {i.step}
              </button>
            </>
          )}
        </li>
      ))}
    </ul>
  );
}

/** Step 4 — Submit (UI design §6.8). The checklist is collected here; submission itself
 * arrives with the workflow increment (I-8). */
export function SubmitStep({
  unitId,
  label,
  state,
  onGo,
  onNotify,
}: {
  unitId: number;
  label: string;
  state: WorkflowState | undefined;
  onGo: (step: string) => void;
  onNotify: (tone: "success" | "error", text: string) => void;
}) {
  const checklist = useChecklist(unitId);
  const blocking = (checklist.data ?? []).filter((i) => i.severity === "blocking").length;
  const warnings = (checklist.data ?? []).filter((i) => i.severity === "warning").length;
  return (
    <>
      {checklist.data && (
        <p>
          {blocking > 0 ? `${blocking} ${blocking === 1 ? "item must" : "items must"} be fixed before submitting.` : "Nothing blocks submission."} {warnings} {warnings === 1 ? "warning" : "warnings"}.
        </p>
      )}
      <Checklist unitId={unitId} onGo={onGo} />
      {state && <SubmitForm unitId={unitId} label={label} state={state} blocking={blocking} onNotify={onNotify} />}
    </>
  );
}
