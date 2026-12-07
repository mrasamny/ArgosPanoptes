import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { api } from "../api/client";
import { call, formatDateTime, problemText, useInvalidate } from "../admin/data";
import { STATUS } from "../sections/data";
import { Alert, Button, Modal, SelectField, tableStyles } from "../ui";
import { RKEYS, useFinalizationPreview, useReportPeriods, useSnapshots } from "./data";
import styles from "./reports.module.css";

/** The program's finalized reports and "Finalize…" (UI design §11.7; US-28). Finalizing
 * stores an immutable snapshot; each listed report states its date and methodology, and is
 * labelled when its definitions differ from the newest one's (AC-28.3) or when it was
 * reissued under the small-population rule (AC-28.4). */
export function Finalized({ program, term }: { program: number; term: number }) {
  const snapshots = useSnapshots(program);
  const periods = useReportPeriods();
  const mine = (periods.data ?? []).filter((p) => p.term_id === term);
  const [period, setPeriod] = useState<number | null>(null);
  const chosen = period ?? mine[0]?.id ?? null;
  const preview = useFinalizationPreview(program, chosen);
  const [open, setOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const invalidate = useInvalidate();
  const navigate = useNavigate();

  async function finalize() {
    if (chosen === null) return;
    setError(null);
    try {
      const s = await call(api.POST("/api/v1/reports/programs/{program_id}/snapshots", { params: { path: { program_id: program } }, body: { period_id: chosen } }));
      setOpen(false);
      await invalidate(RKEYS.snapshots(program));
      void navigate(`/reports/snapshots/${s.id}`);
    } catch (err) {
      setError(problemText(err));
    }
  }

  const p = preview.data;
  return (
    <section aria-labelledby="finalized-heading" className={styles.block}>
      <h2 id="finalized-heading">Finalized reports</h2>
      {snapshots.isError && <Alert tone="error" title={problemText(snapshots.error)} />}
      {error && <Alert tone="error" title={error} />}
      {snapshots.data && snapshots.data.length === 0 && <p>No report of this program has been finalized yet.</p>}
      {snapshots.data && snapshots.data.length > 0 && (
        <div className={tableStyles.wrap}>
          <table className={tableStyles.table}>
            <caption>Finalized program reports, newest first</caption>
            <thead>
              <tr>
                <th scope="col">Period</th>
                <th scope="col">Finalized</th>
                <th scope="col">Sections</th>
                <th scope="col">Methodology</th>
                <th scope="col">Notes</th>
              </tr>
            </thead>
            <tbody>
              {snapshots.data.map((s) => (
                <tr key={s.id}>
                  <th scope="row">
                    <Link to={`/reports/snapshots/${s.id}`}>{s.period}</Link>
                  </th>
                  <td>
                    {formatDateTime(s.finalized_at)} by {s.finalized_by}
                  </td>
                  <td>{s.units}</td>
                  <td>{s.methodology_version}</td>
                  <td>
                    {[s.reissued ? "Reissued: amended under the small-population rule" : "", s.definitions_differ ? "Outcome definitions or methodology differ from the newest report: compare with care" : "", s.mixed_definitions ? "Combines results read under different versions of a CLO's definition" : ""]
                      .filter(Boolean)
                      .join(" · ") || "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {mine.length === 0 && periods.data && <p className={styles.note}>To finalize this program's report, an Administrator first defines a period for this term (with or without its sessions).</p>}
      {mine.length > 0 && p?.can_finalize && (
        <>
          {mine.length > 1 && (
            <SelectField label="Period to finalize" value={chosen ? String(chosen) : ""} onChange={(v) => setPeriod(Number(v))} options={mine.map((x) => ({ value: String(x.id), label: x.name }))} />
          )}
          <p>
            <Button onPress={() => setOpen(true)}>Finalize the report for {p.period}…</Button>
          </p>
        </>
      )}
      {open && p && (
        <Modal
          title={`Finalize program report · ${p.period}`}
          isOpen
          role="alertdialog"
          onOpenChange={(o) => !o && setOpen(false)}
          actions={
            <>
              <Button onPress={() => void finalize()} isDisabled={p.included.length === 0}>
                Finalize
              </Button>
              <Button variant="secondary" onPress={() => setOpen(false)}>
                Cancel
              </Button>
            </>
          }
        >
          <p>
            Included: {p.included.length} finalized {p.included.length === 1 ? "section" : "sections"}.
            {p.included.some((u) => u.reopened) && " Reopened sections are included with their last finalized results."}
          </p>
          {p.not_included.length > 0 && (
            <>
              <p>
                Not included: {p.not_included.length} {p.not_included.length === 1 ? "section" : "sections"} not finalized.
              </p>
              <ul>
                {p.not_included.map((u) => (
                  <li key={u.unit_id}>
                    {u.label}: {STATUS[u.status] ?? u.status}
                    {u.pending_assignment ? " (course pending assignment)" : ""}
                  </li>
                ))}
              </ul>
            </>
          )}
          {p.not_required > 0 && <p>{p.not_required} not required.</p>}
          <p>After finalization this report cannot change. A correction under the small-population rule would reissue it with a note.</p>
        </Modal>
      )}
    </section>
  );
}
