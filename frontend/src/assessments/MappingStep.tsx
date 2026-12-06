import { useState } from "react";
import { api } from "../api/client";
import { call, problemText, useInvalidate } from "../admin/data";
import { Alert, Button, Modal, tableStyles } from "../ui";
import styles from "./assessments.module.css";
import { AKEYS, MODE_LABEL, useCopySources, useMappings, type CopyResult, type MappedInstrument, type UnitMappings } from "./data";

type Clo = UnitMappings["clos"][number];
type Mode = "total" | "items";

/** Step 2 — Mapping (UI design §6.5; US-18, US-19). Each checkbox is saved as it changes. */
export function MappingStep({ unitId, editable }: { unitId: number; editable: boolean }) {
  const mappings = useMappings(unitId);
  const invalidate = useInvalidate();
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState<string>("");
  const [copying, setCopying] = useState(false);
  // The box shows the user's choice at once; the saved state replaces it after the refresh,
  // and a refused change reverts to the saved state.
  const [optimistic, setOptimistic] = useState<Record<string, boolean>>({});
  const refresh = () => invalidate(AKEYS.mappings(unitId), AKEYS.checklist(unitId), AKEYS.preview(unitId), AKEYS.unit(unitId));

  async function toggle(component: number, clo: number, mapped: boolean, label: string) {
    const key = `${component}:${clo}`;
    setError(null);
    setSaved("");
    setOptimistic((o) => ({ ...o, [key]: mapped }));
    try {
      await call(api.PUT("/api/v1/units/{unit_id}/mappings", { params: { path: { unit_id: unitId } }, body: { component_id: component, clo_id: clo, mapped } }));
      setSaved(`Saved: ${label} ${mapped ? "mapped" : "unmapped"}.`);
    } catch (err) {
      setError(problemText(err));
    }
    await refresh();
    setOptimistic((o) => Object.fromEntries(Object.entries(o).filter(([k]) => k !== key)));
  }

  const data = mappings.data;
  return (
    <>
      {mappings.isError && <Alert tone="error" title={problemText(mappings.error)} />}
      {error && <Alert tone="error" title={error} />}
      <p className={styles.note} role="status" aria-live="polite">
        {saved}
      </p>
      {data && data.instruments.length === 0 && <p>Add evidence first; then map each instrument to the CLOs it measures.</p>}
      {data && data.clos.length === 0 && data.instruments.length > 0 && <Alert tone="warning" title="This course has no active CLOs for this term, so nothing can be mapped yet." />}
      {data && data.instruments.length > 0 && data.clos.length > 0 && (
        <>
          {editable && (
            <p>
              <Button variant="secondary" onPress={() => setCopying(true)}>
                Copy mappings from another section…
              </Button>
            </p>
          )}
          <details className={styles.explain}>
            <summary>What the mapping mode means</summary>
            <p>
              Map either an instrument&apos;s total score or its individual questions or rubric criteria, never both. Mapping the questions counts one observation per question for each student, so it gives the instrument
              more weight than mapping its total. For example, a 10-question exam taken by 30 students contributes 300 observations by question, or 30 by its total.
            </p>
          </details>
          {data.instruments.map((i) => (
            <InstrumentGrid key={i.id} unitId={unitId} instrument={i} clos={data.clos} otherClos={data.other_clos} editable={editable} optimistic={optimistic} onToggle={toggle} onChanged={refresh} onError={setError} />
          ))}
          <p>
            Coverage:{" "}
            {data.coverage.map((c, n) => {
              const code = data.clos.find((x) => x.clo_id === c.clo_id)?.code ?? "";
              return (
                <span key={c.clo_id}>
                  {n > 0 && " · "}
                  {code} {c.mapped ? "mapped" : "not mapped"}
                </span>
              );
            })}
          </p>
        </>
      )}
      {copying && <CopyDialog unitId={unitId} onClose={() => setCopying(false)} onApplied={refresh} />}
    </>
  );
}

function InstrumentGrid({
  unitId,
  instrument,
  clos,
  otherClos,
  editable,
  optimistic,
  onToggle,
  onChanged,
  onError,
}: {
  unitId: number;
  instrument: MappedInstrument;
  clos: Clo[];
  otherClos: Clo[];
  editable: boolean;
  optimistic: Record<string, boolean>;
  onToggle: (component: number, clo: number, mapped: boolean, label: string) => Promise<void>;
  onChanged: () => Promise<unknown>;
  onError: (message: string | null) => void;
}) {
  const [pending, setPending] = useState<Mode | null>(null);
  const [busy, setBusy] = useState(false);
  const mode = instrument.selection_mode;
  const level = mode === "total" ? "total" : "item";
  const rows = instrument.components.filter((c) => c.level === level);
  const hidden = instrument.components.length - rows.length;
  const mappedCount = instrument.components.reduce((n, c) => n + c.clo_ids.length, 0);
  const has = (l: string) => instrument.components.some((c) => c.level === l);
  const id = `instrument-${instrument.id}`;
  // CLOs not active this term appear only while a mapping to them remains, so it can be
  // removed (REV-036 I6-002); they can be unticked, never ticked.
  const inactive = new Set(otherClos.map((c) => c.clo_id));
  const columns = [...clos, ...otherClos.filter((c) => instrument.components.some((x) => x.clo_ids.includes(c.clo_id)))];
  const codeOf = (clo: number) => columns.find((c) => c.clo_id === clo)?.code ?? "a CLO";

  async function keep(component: number, clo: number) {
    onError(null);
    try {
      await call(api.POST("/api/v1/units/{unit_id}/mappings/review", { params: { path: { unit_id: unitId } }, body: { component_id: component, clo_id: clo } }));
    } catch (err) {
      onError(problemText(err));
    }
    await onChanged();
  }

  async function switchMode(next: Mode) {
    setBusy(true);
    onError(null);
    try {
      await call(
        api.PUT("/api/v1/units/{unit_id}/instruments/{instrument_id}/mode", {
          params: { path: { unit_id: unitId, instrument_id: instrument.id } },
          body: { selection_mode: next, confirm: true },
        }),
      );
    } catch (err) {
      onError(problemText(err));
    }
    setPending(null);
    setBusy(false);
    await onChanged();
  }

  function choose(next: Mode) {
    if (next === mode) return;
    if (mappedCount > 0) setPending(next);
    else void switchMode(next);
  }

  return (
    <section aria-labelledby={id} className={styles.instrument}>
      <h3 id={id}>{instrument.name}</h3>
      {instrument.evidence_type === "indirect" && <p className={styles.note}>Indirect evidence: it is reported, but does not count toward attainment.</p>}
      <fieldset className={styles.choices} disabled={!editable || busy}>
        <legend>Mapping mode for {instrument.name}</legend>
        {(["total", "items"] as const).map((m) => (
          <label key={m} className={styles.choice}>
            <input type="radio" name={`${id}-mode`} checked={mode === m} disabled={!has(m === "total" ? "total" : "item")} onChange={() => choose(m)} />
            {MODE_LABEL[m]}
          </label>
        ))}
      </fieldset>
      {rows.length === 0 ? (
        <p className={styles.note}>Nothing in this instrument can be mapped in this mode.</p>
      ) : (
        <div className={tableStyles.wrap}>
          <table className={tableStyles.table}>
            <caption>{instrument.name}: components and CLOs</caption>
            <thead>
              <tr>
                <th scope="col">Component</th>
                {columns.map((c) => (
                  <th scope="col" key={c.clo_id} title={c.description}>
                    {c.code}
                    {inactive.has(c.clo_id) && (
                      <>
                        {" "}
                        <span className={styles.note}>(not active this term)</span>
                      </>
                    )}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((c) => (
                <tr key={c.id}>
                  <th scope="row">
                    {c.title}
                    {c.max_score && (
                      <>
                        {" "}
                        <span className={styles.note}>(max {c.max_score})</span>
                      </>
                    )}
                    {c.clo_ids.length === 0 && (
                      <>
                        {" "}
                        <span className={styles.note}>(not mapped)</span>
                      </>
                    )}
                    {c.review_clo_ids.length > 0 && (
                      <span className={styles.review}>
                        <span className={styles.note}>Maximum or minimum changed since mapped. Check each mapping:</span>
                        {c.review_clo_ids.map((clo) => (
                          <Button key={clo} variant="quiet" isDisabled={!editable} onPress={() => void keep(c.id, clo)}>
                            Keep {c.title} mapped to {codeOf(clo)}
                          </Button>
                        ))}
                      </span>
                    )}
                  </th>
                  {columns.map((clo) => {
                    const checked = optimistic[`${c.id}:${clo.clo_id}`] ?? c.clo_ids.includes(clo.clo_id);
                    const label = `${c.title} to ${clo.code}`;
                    return (
                      <td key={clo.clo_id}>
                        <input type="checkbox" aria-label={`Map ${label}`} checked={checked} disabled={!editable || (inactive.has(clo.clo_id) && !checked)} onChange={() => void onToggle(c.id, clo.clo_id, !checked, label)} />
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {hidden > 0 && (
        <p className={styles.note}>
          {hidden} {mode === "total" ? "question or criterion rows are" : "total rows are"} hidden in this mode.
        </p>
      )}
      <Modal
        title={`Switch ${instrument.name} to ${(pending ? (MODE_LABEL[pending] ?? "") : "").toLowerCase()}?`}
        isOpen={pending !== null}
        onOpenChange={(open) => !open && setPending(null)}
        role="alertdialog"
        actions={
          <>
            <Button variant="secondary" onPress={() => setPending(null)}>
              Cancel
            </Button>
            <Button isDisabled={busy} onPress={() => pending && void switchMode(pending)}>
              Switch and remove mappings
            </Button>
          </>
        }
      >
        <p>
          Switching {instrument.name} removes its {mappedCount} current {mappedCount === 1 ? "mapping" : "mappings"}.{" "}
          {pending === "items"
            ? "Results will count each question or criterion as separate evidence, which gives this instrument more weight."
            : "Results will count only the total score, which gives this instrument less weight."}
        </p>
      </Modal>
    </section>
  );
}

function CopyDialog({ unitId, onClose, onApplied }: { unitId: number; onClose: () => void; onApplied: () => Promise<unknown> }) {
  const sources = useCopySources(unitId, true);
  const [source, setSource] = useState<number | null>(null);
  const [result, setResult] = useState<CopyResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function run(apply: boolean) {
    if (source === null) return;
    setBusy(true);
    setError(null);
    try {
      const r = await call(api.POST("/api/v1/units/{unit_id}/mappings/copy", { params: { path: { unit_id: unitId } }, body: { source_unit_id: source, apply } }));
      setResult(r);
      if (apply) await onApplied();
    } catch (err) {
      setError(problemText(err));
    }
    setBusy(false);
  }

  const applied = result?.applied ?? false;
  return (
    <Modal
      title="Copy mappings from another section"
      isOpen
      onOpenChange={(open) => !open && onClose()}
      actions={
        <>
          <Button variant="secondary" onPress={onClose}>
            {applied ? "Close" : "Cancel"}
          </Button>
          {!result && (
            <Button isDisabled={source === null || busy} onPress={() => void run(false)}>
              Show what will be copied
            </Button>
          )}
          {result && !applied && result.added > 0 && (
            <Button isDisabled={busy} onPress={() => void run(true)}>
              Copy {result.added} {result.added === 1 ? "mapping" : "mappings"}
            </Button>
          )}
        </>
      }
    >
      {sources.isError && <Alert tone="error" title={problemText(sources.error)} />}
      {error && <Alert tone="error" title={error} />}
      {sources.data && sources.data.length === 0 && <p>No other section of this course this term is available to copy from.</p>}
      {sources.data && sources.data.length > 0 && !result && (
        <fieldset className={styles.choices}>
          <legend>Copy from</legend>
          {sources.data.map((s) => (
            <label key={s.unit_id} className={styles.choice}>
              <input type="radio" name="copy-source" checked={source === s.unit_id} onChange={() => setSource(s.unit_id)} />
              {s.label} ({s.mappings} {s.mappings === 1 ? "mapping" : "mappings"})
            </label>
          ))}
        </fieldset>
      )}
      {result && (
        <>
          <p role="status">
            {applied
              ? `${result.added} ${result.added === 1 ? "mapping was" : "mappings were"} copied. Your existing mappings were kept.`
              : `${result.added} ${result.added === 1 ? "mapping" : "mappings"} will be added. Your existing mappings are kept.`}
          </p>
          <ul>
            {result.instruments.map((i) => (
              <li key={i.name}>
                <strong>{i.name}</strong>
                {!i.matched && ": not in this section; nothing copied."}
                {i.matched && (
                  <>
                    {i.mode_change && ` Mode set to ${MODE_LABEL[i.selection_mode]?.toLowerCase()}.`}
                    {i.add.length > 0 && ` Adds: ${i.add.map((a) => `${a.component} → ${a.clo_code}`).join(", ")}.`}
                    {i.already > 0 && ` ${i.already} already mapped.`}
                  </>
                )}
                {i.unmatched.length > 0 && <> Not found here: {i.unmatched.join(", ")}.</>}
                {i.conflicts.map((c) => (
                  <span key={c}> {c}</span>
                ))}
              </li>
            ))}
          </ul>
        </>
      )}
    </Modal>
  );
}
