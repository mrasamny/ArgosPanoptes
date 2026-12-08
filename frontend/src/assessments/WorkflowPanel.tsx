import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../api/client";
import adminStyles from "../admin/admin.module.css";
import { call, formatDateTime, problemText, useInvalidate } from "../admin/data";
import { STATUS } from "../sections/data";
import { Alert, Button, Modal, TextField, tableStyles } from "../ui";
import { AKEYS } from "./data";
import styles from "./assessments.module.css";
import { WKEYS, finalizeUnit, formatDate, reassignUnit, reopenUnit, returnUnit, submitUnit, type WorkflowState } from "./workflow";

const STUDENT_WARNING = "Do not include student names or other student information.";

type Notify = (tone: "success" | "error", text: string) => void;

function useRefresh() {
  const invalidate = useInvalidate();
  return () => invalidate(AKEYS.all, WKEYS.all, ["sections"], ["reports"]);
}

/** The banner at the top of the workspace (UI design §6.2, §6.9): returned with the
 * Director's comment, reopened with its reason, submitted or finalized. */
export function WorkflowBanner({ state }: { state: WorkflowState }) {
  if (state.status === "returned" && state.returned) {
    return (
      <Alert tone="warning" title={`Returned for revision on ${formatDate(state.returned.at)} by ${state.returned.by}.`}>
        <p className={styles.preserve}>{state.returned.comment}</p>
      </Alert>
    );
  }
  if (state.reopened && state.status !== "finalized" && state.status !== "submitted") {
    return (
      <Alert tone="info" title={`Reopened on ${formatDate(state.reopened.reopened_at)}${state.reopened.by ? ` by ${state.reopened.by}` : ""}: ${state.reopened.reason ?? ""}`}>
        The previous finalized results stay in official reports until this is finalized again.
      </Alert>
    );
  }
  if (state.status === "submitted") {
    return (
      <Alert tone="info" title={`Submitted on ${formatDate(state.submitted_at)} by ${state.submitted_by ?? "—"}. Its evidence cannot change unless it is returned.`}>
        {state.submitted_note && <p className={styles.preserve}>Note to the Director: {state.submitted_note}</p>}
      </Alert>
    );
  }
  if (state.status === "finalized") {
    return <Alert tone="success" title={`Finalized on ${formatDate(state.finalized_at)} by ${state.finalized_by ?? "—"}. Its results are official and can change only if it is reopened.`} />;
  }
  if (state.status === "not_required") {
    return <Alert tone="info" title="This section's assessment is marked not required. A Director can make it required again." />;
  }
  return null;
}

/** Step 4 (UI design §6.8): the note to the Director and the confirmation. */
export function SubmitForm({ unitId, label, state, blocking, onNotify }: { unitId: number; label: string; state: WorkflowState; blocking: number; onNotify: Notify }) {
  const [note, setNote] = useState("");
  const [confirming, setConfirming] = useState(false);
  const refresh = useRefresh();
  if (!state.can_submit) {
    return state.status === "submitted" || state.status === "finalized" ? null : (
      <p className={styles.note}>Only the section's instructor submits its assessment.</p>
    );
  }
  async function submit() {
    try {
      await submitUnit(unitId, note);
      setConfirming(false);
      onNotify("success", `${label} was submitted for review.`);
      await refresh();
    } catch (err) {
      setConfirming(false);
      onNotify("error", problemText(err));
    }
  }
  return (
    <>
      <p>After you submit, you cannot change this assessment unless your Director returns it to you.</p>
      <TextField label="Note to your Director (optional)" value={note} onChange={setNote} description={STUDENT_WARNING} />
      <Button onPress={() => setConfirming(true)} isDisabled={blocking > 0}>
        Submit for review
      </Button>
      {confirming && (
        <Modal
          title={`Submit ${label} for review?`}
          isOpen
          role="alertdialog"
          onOpenChange={(o) => !o && setConfirming(false)}
          actions={
            <>
              <Button onPress={() => void submit()}>Submit</Button>
              <Button variant="secondary" onPress={() => setConfirming(false)}>
                Cancel
              </Button>
            </>
          }
        >
          <p>You will not be able to change it unless it is returned.</p>
        </Modal>
      )}
    </>
  );
}

type Dialog = "return" | "finalize" | "reopen" | "reassign" | null;

/** Director and Administrator actions (UI design §8.2, §8.3). Finalize is absent, with an
 * explanation, when the caller cannot finalize (AC-27.3, AC-06.5, BR-R15). */
export function ReviewActions({ unitId, label, state, onNotify }: { unitId: number; label: string; state: WorkflowState; onNotify: Notify }) {
  const [dialog, setDialog] = useState<Dialog>(null);
  const [text, setText] = useState("");
  const refresh = useRefresh();
  const open = (d: Dialog) => {
    setText("");
    setDialog(d);
  };
  async function run(action: () => Promise<unknown>, done: string) {
    try {
      await action();
      setDialog(null);
      onNotify("success", done);
      await refresh();
    } catch (err) {
      setDialog(null);
      onNotify("error", problemText(err));
    }
  }
  const any = state.can_return || state.can_finalize || state.can_reopen || state.can_reassign || state.finalize_note;
  if (!any) return null;
  return (
    <section className={adminStyles.section} aria-labelledby="review-actions">
      <h2 id="review-actions">Review</h2>
      {state.fallback && state.can_finalize && <Alert tone="info" title="No Director of the responsible program can finalize this assessment (none is assigned, or the only one submitted it), so an Administrator finalizes it or returns it for revision." />}
      {state.finalize_note && <p>{state.finalize_note}</p>}
      <div className={styles.actionsRow}>
        {state.can_return && (
          <Button variant="secondary" onPress={() => open("return")}>
            Return for revision…
          </Button>
        )}
        {state.can_finalize && <Button onPress={() => open("finalize")}>Finalize…</Button>}
        {state.can_reopen && (
          <Button variant="secondary" onPress={() => open("reopen")}>
            Reopen…
          </Button>
        )}
        {state.can_reassign && (
          <Button variant="secondary" onPress={() => open("reassign")}>
            Reassign…
          </Button>
        )}
      </div>
      {dialog === "return" && (
        <Modal
          title={`Return ${label} for revision`}
          isOpen
          onOpenChange={(o) => !o && setDialog(null)}
          actions={
            <>
              <Button isDisabled={!text.trim()} onPress={() => void run(() => returnUnit(unitId, text), `${label} was returned for revision.`)}>
                Return
              </Button>
              <Button variant="secondary" onPress={() => setDialog(null)}>
                Cancel
              </Button>
            </>
          }
        >
          <TextField label="What needs to change?" value={text} onChange={setText} isRequired description={`The instructor sees this on their task list. ${STUDENT_WARNING}`} />
        </Modal>
      )}
      {dialog === "finalize" && (
        <Modal
          title={`Finalize ${label}?`}
          isOpen
          role="alertdialog"
          onOpenChange={(o) => !o && setDialog(null)}
          actions={
            <>
              <Button onPress={() => void run(() => finalizeUnit(unitId), `${label} was finalized. Its results are official.`)}>Finalize</Button>
              <Button variant="secondary" onPress={() => setDialog(null)}>
                Cancel
              </Button>
            </>
          }
        >
          <p>Its results become official and can be changed only by reopening.</p>
        </Modal>
      )}
      {dialog === "reopen" && (
        <Modal
          title={`Reopen ${label}`}
          isOpen
          onOpenChange={(o) => !o && setDialog(null)}
          actions={
            <>
              <Button isDisabled={!text.trim()} onPress={() => void run(() => reopenUnit(unitId, text), `${label} was reopened.`)}>
                Reopen
              </Button>
              <Button variant="secondary" onPress={() => setDialog(null)}>
                Cancel
              </Button>
            </>
          }
        >
          <p>The finalized results stay in official reports until this is finalized again.</p>
          <TextField label="Reason" value={text} onChange={setText} isRequired description={STUDENT_WARNING} />
        </Modal>
      )}
      {dialog === "reassign" && <ReassignDialog unitId={unitId} label={label} onClose={() => setDialog(null)} onRun={run} />}
    </section>
  );
}

/** AC-27.6: reassign to another person, or to oneself, with a reason. */
function ReassignDialog({ unitId, label, onClose, onRun }: { unitId: number; label: string; onClose: () => void; onRun: (a: () => Promise<unknown>, done: string) => Promise<void> }) {
  const [q, setQ] = useState("");
  const [reason, setReason] = useState("");
  const [chosen, setChosen] = useState<{ id: number; name: string } | null>(null);
  const results = useQuery({
    queryKey: ["instructors", q],
    enabled: q.trim().length >= 2,
    queryFn: () => call(api.GET("/api/v1/instructors", { params: { query: { q: q.trim() } } })),
  });
  return (
    <Modal
      title={`Reassign ${label}`}
      isOpen
      onOpenChange={(o) => !o && onClose()}
      actions={
        <>
          <Button isDisabled={!chosen || !reason.trim()} onPress={() => chosen && void onRun(() => reassignUnit(unitId, chosen.id, reason), `${label} was reassigned to ${chosen.name}.`)}>
            Reassign
          </Button>
          <Button variant="secondary" onPress={onClose}>
            Cancel
          </Button>
        </>
      }
    >
      <p>The assessment becomes theirs to complete and submit. The current instructors can still read it.</p>
      <TextField label="Search by name or username" value={q} onChange={setQ} description="At least two characters." />
      {results.data && results.data.length === 0 && <p>No active account matches.</p>}
      {results.data && results.data.length > 0 && (
        <ul aria-label="Matching accounts">
          {results.data.map((p) => (
            <li key={p.id}>
              <label>
                <input type="radio" name="assignee" checked={chosen?.id === p.id} onChange={() => setChosen({ id: p.id, name: p.display_name })} /> {p.display_name} ({p.username})
              </label>
            </li>
          ))}
        </ul>
      )}
      <TextField label="Reason" value={reason} onChange={setReason} isRequired description={STUDENT_WARNING} />
    </Modal>
  );
}

const KIND: Record<string, string> = { transition: "Status change", reassignment: "Reassigned" };

/** The workflow events, with comments (UI design §8.2 "History"; AC-27.1). */
export function History({ state }: { state: WorkflowState }) {
  if (state.history.length === 0) return null;
  return (
    <details className={adminStyles.section}>
      <summary>History ({state.history.length})</summary>
      <div className={tableStyles.wrap}>
        <table className={tableStyles.table}>
          <caption>Workflow history</caption>
          <thead>
            <tr>
              <th scope="col">When</th>
              <th scope="col">Who</th>
              <th scope="col">What</th>
              <th scope="col">Comment</th>
            </tr>
          </thead>
          <tbody>
            {state.history.map((e) => (
              <tr key={e.id}>
                <th scope="row">{formatDateTime(e.occurred_at)}</th>
                <td>{e.actor}</td>
                <td>{e.kind === "transition" ? `${STATUS[e.from_status] ?? e.from_status} → ${STATUS[e.to_status] ?? e.to_status}` : KIND[e.kind]}</td>
                <td className={styles.preserve}>{e.comment ?? ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
