import { useState } from "react";
import { Link } from "react-router";
import { formatDateTime, problemText, useInvalidate } from "../admin/data";
import { Alert, Button, Modal, TextField } from "../ui";
import { FKEYS, STUDENT_WARNING, about, createFinding, input, linkText, reportLink, rewriteFinding, useFindings, type Finding, type FindingScope, type FindingTarget } from "./data";
import styles from "./findings.module.css";

/** "Findings (n)" on a result card, and its panel (UI design §12; US-32). The panel states
 * what a new finding will be linked to (AC-32.2), warns against student information and
 * small-section statistics (AC-32.4), and lists the existing findings with their links.
 * Indicators are not findings: they stay on the card under their own label (AC-32.3). */
export function FindingsButton({ scope, target, title, linkedTo }: { scope: FindingScope; target: FindingTarget; title: string; linkedTo: string }) {
  const q = useFindings(scope);
  const [open, setOpen] = useState(false);
  const found = q.data ? about(q.data.findings, target) : [];
  // Nothing to show and nothing the viewer may add: no button.
  if (!q.data || (found.length === 0 && !q.data.can_write)) return null;
  return (
    <>
      <Button variant="secondary" onPress={() => setOpen(true)}>
        Findings ({found.length})
      </Button>
      {open && <FindingsDialog scope={scope} target={target} title={title} linkedTo={linkedTo} found={found} canWrite={q.data.can_write} onClose={() => setOpen(false)} />}
    </>
  );
}

function FindingsDialog({
  scope,
  target,
  title,
  linkedTo,
  found,
  canWrite,
  onClose,
}: {
  scope: FindingScope;
  target: FindingTarget;
  title: string;
  linkedTo: string;
  found: Finding[];
  canWrite: boolean;
  onClose: () => void;
}) {
  const [text, setText] = useState("");
  const [editing, setEditing] = useState<Finding | null>(null);
  const [message, setMessage] = useState<{ tone: "success" | "error"; text: string } | null>(null);
  const invalidate = useInvalidate();

  async function save() {
    setMessage(null);
    try {
      if (editing) await rewriteFinding(editing, text);
      else await createFinding(input(scope, target, text));
      setText("");
      setEditing(null);
      setMessage({ tone: "success", text: "The finding was saved." });
      await invalidate(FKEYS.all, ["tasks"]);
    } catch (err) {
      setMessage({ tone: "error", text: problemText(err) });
    }
  }

  return (
    <Modal
      title={`Findings · ${title}`}
      isOpen
      onOpenChange={(o) => !o && onClose()}
      actions={
        <Button variant="secondary" onPress={onClose}>
          Close
        </Button>
      }
    >
      {message && <Alert tone={message.tone} title={message.text} />}
      {canWrite && (
        <div className={styles.form}>
          <p className={styles.link}>{editing ? `Rewriting your finding. It stays linked to ${linkText(editing)}.` : `A new finding is linked to ${linkedTo}.`}</p>
          <TextField label={editing ? "Finding text" : "New finding"} multiline value={text} onChange={setText} description={STUDENT_WARNING} />
          <div className={styles.row}>
            <Button isDisabled={!text.trim()} onPress={() => void save()}>
              Save
            </Button>
            {editing && (
              <Button
                variant="secondary"
                onPress={() => {
                  setEditing(null);
                  setText("");
                }}
              >
                Cancel
              </Button>
            )}
          </div>
        </div>
      )}
      <h3 className={styles.subhead}>Existing findings</h3>
      {found.length === 0 ? <p>No findings yet.</p> : <FindingList found={found} onEdit={canWrite ? (f) => { setEditing(f); setText(f.needs_review ? "" : f.body); } : undefined} />}
    </Modal>
  );
}

/** Findings with author, date, link and, for the author, Edit or Rewrite (UI design §12). */
export function FindingList({ found, onEdit, showSubject }: { found: Finding[]; onEdit?: (f: Finding) => void; showSubject?: boolean }) {
  return (
    <ul className={styles.list}>
      {found.map((f) => (
        <li key={f.id} className={styles.item}>
          <p className={styles.meta}>
            {showSubject && <strong>{reportLink(f) ? <Link to={reportLink(f) ?? "/reports"}>{f.subject}</Link> : f.subject} · </strong>}
            {f.author} · {formatDateTime(f.created_at)}
            {f.updated_at !== f.created_at && ` · edited ${formatDateTime(f.updated_at)}`} · linked to {linkText(f)}
          </p>
          {f.needs_review && <Alert tone="warning" title={f.mine ? "Needs your review: the text was removed after a correction under the small-population rule. Please rewrite it." : "Awaiting its author's review after a correction under the small-population rule."} />}
          {!f.needs_review && <p className={styles.body}>{f.body}</p>}
          {f.full_detail_only && <p className={styles.meta}>Shown only to people with full detail of this course: its result could be hidden from others.</p>}
          {f.mine && onEdit && (
            <Button variant="secondary" onPress={() => onEdit(f)}>
              {f.needs_review ? "Rewrite" : "Edit"}
            </Button>
          )}
        </li>
      ))}
    </ul>
  );
}
