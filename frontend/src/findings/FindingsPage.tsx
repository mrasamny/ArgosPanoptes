import { useState } from "react";
import { problemText, useInvalidate } from "../admin/data";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, Modal, TextField, usePageTitle } from "../ui";
import { FKEYS, STUDENT_WARNING, linkText, rewriteFinding, useMyFindings, type Finding } from "./data";
import { FindingList } from "./FindingsPanel";
import styles from "./findings.module.css";

/** The findings you wrote (UI design §5, §12; S-13 list). Findings flagged after a
 * correction under the small-population rule come first, to be rewritten (D-103 – D-105). */
export function FindingsPage() {
  usePageTitle("Your findings");
  const q = useMyFindings();
  const [editing, setEditing] = useState<Finding | null>(null);
  const [text, setText] = useState("");
  const [message, setMessage] = useState<{ tone: "success" | "error"; text: string } | null>(null);
  const invalidate = useInvalidate();
  const flagged = (q.data ?? []).filter((f) => f.needs_review).length;

  async function save() {
    if (!editing) return;
    try {
      await rewriteFinding(editing, text);
      setEditing(null);
      setMessage({ tone: "success", text: "The finding was saved." });
      await invalidate(FKEYS.all, ["tasks"]);
    } catch (err) {
      setEditing(null);
      setMessage({ tone: "error", text: problemText(err) });
    }
  }

  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Your findings" }]} />
      <h1>Your findings</h1>
      <p>Findings interpret results. Add one from the Findings button on a result in Reports.</p>
      {q.isError && <Alert tone="error" title={problemText(q.error)} />}
      {message && <Alert tone={message.tone} title={message.text} />}
      {flagged > 0 && <Alert tone="warning" title={`${flagged} ${flagged === 1 ? "finding needs" : "findings need"} your review: the text was removed after a correction under the small-population rule.`} />}
      {q.data && q.data.length === 0 && <p>You have not written any findings.</p>}
      {q.data && q.data.length > 0 && (
          <FindingList
            found={q.data}
            showSubject
            onEdit={(f) => {
              setEditing(f);
              setText(f.needs_review ? "" : f.body);
            }}
          />
      )}
      {editing && (
        <Modal
          title={`${editing.needs_review ? "Rewrite" : "Edit"} finding · ${editing.subject}`}
          isOpen
          onOpenChange={(o) => !o && setEditing(null)}
          actions={
            <>
              <Button isDisabled={!text.trim()} onPress={() => void save()}>
                Save
              </Button>
              <Button variant="secondary" onPress={() => setEditing(null)}>
                Cancel
              </Button>
            </>
          }
        >
          <p className={styles.link}>It stays linked to {linkText(editing)}.</p>
          <TextField label="Finding text" multiline value={text} onChange={setText} description={STUDENT_WARNING} />
        </Modal>
      )}
    </>
  );
}
