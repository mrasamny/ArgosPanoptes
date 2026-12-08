import { useState } from "react";
import { api, ApiError } from "../api/client";
import adminStyles from "../admin/admin.module.css";
import { call, problemText } from "../admin/data";
import styles from "./assessments.module.css";
import { Alert, Button, TextField, tableStyles } from "../ui";
import { CorrectionDialog } from "./CorrectionDialog";
import type { PreviewResult } from "./data";
import { buildPayload, declaration, REASON_LABEL, type DraftInstrument } from "./evidence";

type Choice = "replace" | "new_administration";

/** The shared last step of every anonymous input (UI design §6.3, §6.4): the declared count,
 * the preview and the save. Nothing computed from the scores is shown until a count of at
 * least 5, not below the largest component N, is accepted (AC-14.7); below 5, only the
 * withheld statement and the instrument names appear (AC-13.4). The scores stay in memory
 * and are released when this step closes (AC-13.11). */
export function ReviewImport({
  unitId,
  unitLabel,
  instruments,
  format,
  onSaved,
  onCancel,
}: {
  unitId: number;
  unitLabel: string;
  instruments: DraftInstrument[];
  format: "standard_csv" | "manual";
  onSaved: (message: string) => void;
  onCancel: () => void;
}) {
  const [countText, setCountText] = useState("");
  const [preview, setPreview] = useState<PreviewResult | null>(null);
  const [choices, setChoices] = useState<Record<string, Choice>>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [correcting, setCorrecting] = useState(false);
  const decl = declaration(countText, instruments);
  const names = instruments.map((i) => i.name);

  function changeCount(value: string) {
    setCountText(value);
    setPreview(null);
    setError(null);
  }

  async function showPreview() {
    if (decl.state !== "accepted") return;
    setBusy(true);
    setError(null);
    try {
      const body = buildPayload(instruments, decl.count, format);
      const result = await call(api.POST("/api/v1/units/{unit_id}/evidence/preview", { params: { path: { unit_id: unitId } }, body }));
      setPreview(result);
      setChoices(Object.fromEntries(result.instruments.filter((i) => i.needs_choice).map((i) => [i.key, "replace" as Choice])));
    } catch (err) {
      setError(problemText(err));
    } finally {
      setBusy(false);
    }
  }

  async function save() {
    if (decl.state !== "accepted" || !preview) return;
    setBusy(true);
    setError(null);
    try {
      const body = buildPayload(instruments, decl.count, format, choices);
      const result = await call(api.POST("/api/v1/units/{unit_id}/evidence", { params: { path: { unit_id: unitId } }, body }));
      const saved = result.instruments.filter((i) => i.outcome === "saved").map((i) => i.name);
      const same = result.instruments.filter((i) => i.outcome !== "saved").map((i) => i.name);
      const parts = [];
      if (saved.length) parts.push(`Evidence saved: ${saved.join(", ")}.`);
      if (same.length) parts.push(`${same.join(", ")}: this matches what is already saved. Nothing was changed.`);
      onSaved(parts.join(" "));
    } catch (err) {
      setError(problemText(err));
      setBusy(false);
    }
  }

  async function withhold() {
    setBusy(true);
    setError(null);
    try {
      await call(api.POST("/api/v1/units/{unit_id}/withheld", { params: { path: { unit_id: unitId } }, body: { instrument_names: names } }));
      onSaved(`Evidence withheld (fewer than 5 students). The instruments were recorded as withheld: ${names.join(", ")}.`);
    } catch (err) {
      // Saved evidence exists: this is a correction below 5, which removes all of it (BR-R08)
      // and has its own confirmation (UI design §6.9).
      if (err instanceof ApiError && err.problem.code === "correction_required") setCorrecting(true);
      else setError(problemText(err));
      setBusy(false);
    }
  }

  return (
    <section className={adminStyles.form} aria-labelledby="review-heading">
      {correcting && (
        <CorrectionDialog unitId={unitId} unitLabel={unitLabel} names={names} onCancel={() => setCorrecting(false)} onDone={onSaved} />
      )}
      <h3 id="review-heading">Check and save — {unitLabel}</h3>
      <p>
        Instruments in this {format === "manual" ? "entry" : "file"}: {names.join(", ")}
      </p>
      <TextField
        label="Eligible students in this section"
        value={countText}
        onChange={changeCount}
        inputMode="numeric"
        isRequired
        description="Enrolled at grading, excluding identified withdrawn students and the Canvas Test Student, totalled across a section group."
        errorMessage={
          decl.state === "invalid" ? "Enter a whole number." : decl.state === "inconsistent" ? `The count cannot be lower than the ${decl.n} scores entered for ${decl.title}.` : undefined
        }
      />
      {error && <Alert tone="error" title={error} />}
      {decl.state === "missing" && (
        <>
          <p className={styles.note}>Enter the count to see the preview. Without a count, the evidence is withheld: no scores are stored.</p>
          <div className={styles.actions}>
            <Button variant="secondary" onPress={() => void withhold()} isDisabled={busy}>
              Record as withheld
            </Button>
            <Button variant="quiet" onPress={onCancel}>
              Cancel
            </Button>
          </div>
        </>
      )}
      {decl.state === "withheld" && (
        <>
          <Alert tone="info" title="Evidence withheld (fewer than 5 students).">
            No scores will be stored for {unitLabel}. The instruments named in this {format === "manual" ? "entry" : "file"} will be recorded as withheld: {names.join(", ")}.
          </Alert>
          <div className={styles.actions}>
            <Button onPress={() => void withhold()} isDisabled={busy}>
              Record and close
            </Button>
            <Button variant="quiet" onPress={onCancel}>
              Cancel
            </Button>
          </div>
        </>
      )}
      {decl.state === "accepted" && !preview && (
        <div className={styles.actions}>
          <Button onPress={() => void showPreview()} isDisabled={busy}>
            Preview
          </Button>
          <Button variant="quiet" onPress={onCancel}>
            Cancel
          </Button>
        </div>
      )}
      {(decl.state === "inconsistent" || decl.state === "invalid") && (
        <div className={styles.actions}>
          <Button variant="quiet" onPress={onCancel}>
            Cancel
          </Button>
        </div>
      )}
      {preview && decl.state === "accepted" && (
        <>
          <h4>Preview (not yet saved)</h4>
          {preview.instruments.map((i) => (
            <PreviewInstrument key={i.key} item={i} choice={choices[i.key]} onChoice={(c) => setChoices((all) => (c ? { ...all, [i.key]: c } : Object.fromEntries(Object.entries(all).filter(([k]) => k !== i.key))))} />
          ))}
          <div className={styles.actions}>
            <Button onPress={() => void save()} isDisabled={busy}>
              Save evidence
            </Button>
            <Button variant="quiet" onPress={onCancel}>
              Cancel
            </Button>
          </div>
        </>
      )}
    </section>
  );
}

function changes(i: PreviewResult["instruments"][number]): string[] {
  const out = [];
  if (i.rescored.length) out.push(`Scores changed: ${i.rescored.join(", ")}`);
  if (i.rescaled.length) out.push(`Maximum or minimum changed: ${i.rescaled.join(", ")}`);
  if (i.added.length) out.push(`Added: ${i.added.join(", ")}`);
  if (i.removed.length) out.push(`Removed: ${i.removed.join(", ")}`);
  if (i.reclassified.length) out.push(`Level or type changed (replaced by a new component): ${i.reclassified.join(", ")}`);
  if (i.instrument_changed) out.push("Evidence type or group grading changed");
  if (i.groups.includes("eligibility")) out.push("The number of eligible students changed");
  return out;
}

function PreviewInstrument({ item, choice, onChoice }: { item: PreviewResult["instruments"][number]; choice: Choice | undefined; onChoice: (c: Choice | null) => void }) {
  const headingId = `preview-${item.key.replace(/\W+/g, "-")}`;
  const onlyEligibility = item.classification === "eligibility_correction";
  return (
    <section aria-labelledby={headingId} className={styles.preview}>
      <h5 id={headingId}>{item.name}</h5>
      {item.classification === "new" && <p>New instrument.</p>}
      {item.classification === "duplicate" && (
        <>
          <Alert tone="info" title="This matches what is already saved. Nothing will change." />
          {/* Owner decision D-124 (review finding I5-002): the user may declare that the
              assessment was given again and the scores happen to match. */}
          <label className={styles.choice}>
            <input type="checkbox" checked={choice === "new_administration"} onChange={(e) => onChoice(e.target.checked ? "new_administration" : null)} />
            This is a separate administration with the same scores (the assessment was given twice)
          </label>
        </>
      )}
      {item.needs_choice && (
        <>
          <Alert tone="warning" title="This changes saved evidence.">
            <ul>
              {changes(item).map((c) => (
                <li key={c}>{c}</li>
              ))}
            </ul>
          </Alert>
          {!onlyEligibility && (
            <fieldset className={styles.choices}>
              <legend>What should happen to {item.name}?</legend>
              <label className={styles.choice}>
                <input type="radio" name={`${headingId}-choice`} checked={choice === "replace"} onChange={() => onChoice("replace")} />
                Replace the saved scores (a correction or regrade)
              </label>
              <label className={styles.choice}>
                <input type="radio" name={`${headingId}-choice`} checked={choice === "new_administration"} onChange={() => onChoice("new_administration")} />
                Add as a separate administration (the assessment was given twice)
              </label>
            </fieldset>
          )}
        </>
      )}
      {item.classification !== "duplicate" && (
        <div className={tableStyles.wrap}>
          <table className={tableStyles.table}>
            <caption>{item.name}: observations by component</caption>
            <thead>
              <tr>
                <th scope="col">Component</th>
                <th scope="col">Valid observations</th>
                <th scope="col">Excluded (by reason)</th>
                <th scope="col">Capped / floored</th>
                <th scope="col">Distribution (0 – 5)</th>
              </tr>
            </thead>
            <tbody>
              {item.components.map((c) => (
                <tr key={c.key}>
                  <th scope="row">{c.title}</th>
                  <td>{c.n}</td>
                  <td>{c.exclusions.map((e) => `${e.count} ${REASON_LABEL[e.reason] ?? e.reason}`).join(", ") || "—"}</td>
                  <td>
                    {c.capped_count} / {c.floored_count}
                  </td>
                  <td>
                    {c.distribution.length === 0 ? (
                      "No valid scores; it cannot be calculated."
                    ) : (
                      <details>
                        <summary>{c.distribution.length} values</summary>
                        <Distribution rows={c.distribution} caption={`${c.title}: normalized scores`} />
                      </details>
                    )}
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

export function Distribution({ rows, caption }: { rows: { value: string; count: number }[]; caption: string }) {
  return (
    <table className={tableStyles.table}>
      <caption>{caption}</caption>
      <thead>
        <tr>
          <th scope="col">Score (0 – 5)</th>
          <th scope="col">Observations</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.value}>
            <td>{r.value}</td>
            <td>{r.count}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
