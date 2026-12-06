import { useState, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { api } from "../api/client";
import { call, problemText, type Term } from "../admin/data";
import { Alert, Button, Modal, SelectField, TextField } from "../ui";
import styles from "./curriculum.module.css";
import { termOptions, type OutcomeItem } from "./data";

type ChangeClass = "correction" | "revision" | "replacement" | "discontinuation";

const CHOICES: { value: ChangeClass; label: string; help: string }[] = [
  { value: "correction", label: "Wording only", help: "Fixes a typo or formatting; the meaning is unchanged. Edited in place." },
  { value: "revision", label: "Revision", help: "The outcome's meaning changes, from a later term." },
  { value: "replacement", label: "Replacement", help: "A new outcome replaces this one, from a term." },
  { value: "discontinuation", label: "Discontinue", help: "No longer assessed from a term." },
];

/** The change dialog (UI design §9.2; AC-07.2): every change to a PLO or CLO is classified.
 * Results already finalized are never affected. */
export function ChangeDialog({
  kind,
  outcome,
  terms,
  onClose,
  onDone,
}: {
  kind: "clo" | "plo";
  outcome: OutcomeItem;
  terms: Term[];
  onClose: () => void;
  onDone: (text: string) => void;
}) {
  const latest = outcome.versions.at(-1);
  const shown = outcome.in_effect ?? latest;
  const latestSeq = terms.find((t) => t.id === latest?.effective_from_term_id)?.sequence ?? null;
  const [choice, setChoice] = useState<ChangeClass>("correction");
  const [code, setCode] = useState(shown?.code ?? "");
  const [title, setTitle] = useState(shown?.title ?? "");
  const [description, setDescription] = useState(shown?.description ?? "");
  const [term, setTerm] = useState("");
  const [comparable, setComparable] = useState<"" | "yes" | "no">("");
  const [justification, setJustification] = useState("");
  const [error, setError] = useState<string | null>(null);
  const later = choice === "revision" ? termOptions(terms, latestSeq) : termOptions(terms, latestSeq === null ? null : latestSeq - 1);

  if (!shown) return null;

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!shown) return;
    setError(null);
    const texts = { code, description, ...(kind === "plo" ? { title } : {}) };
    const body =
      choice === "correction"
        ? { change_class: choice, version_id: shown.id, ...texts }
        : choice === "discontinuation"
          ? { change_class: choice, effective_from_term_id: Number(term) }
          : {
              change_class: choice,
              effective_from_term_id: Number(term),
              ...texts,
              ...(choice === "revision" ? { comparable_to_previous: comparable === "yes", ...(comparable === "yes" ? { justification } : {}) } : {}),
            };
    try {
      const path = kind === "clo" ? "/api/v1/clos/{clo_id}/changes" : "/api/v1/plos/{plo_id}/changes";
      const params = kind === "clo" ? { path: { clo_id: outcome.id } } : { path: { plo_id: outcome.id } };
      // The two operations share one request and response shape.
      const result = await call(api.POST(path as "/api/v1/clos/{clo_id}/changes", { params: params as { path: { clo_id: number } }, body }));
      const flagged = result.flagged_mapping_ids.length;
      onDone(
        `${code} was ${choice === "correction" ? "corrected" : choice === "revision" ? "revised" : choice === "replacement" ? "replaced" : "discontinued"}.` +
          (flagged ? ` ${flagged} mapping${flagged === 1 ? "" : "s"} in other programs now need${flagged === 1 ? "s" : ""} confirmation.` : ""),
      );
    } catch (err) {
      setError(problemText(err));
    }
  }

  const needsTerm = choice !== "correction";
  const needsTexts = choice !== "discontinuation";
  return (
    <Modal title={`Change ${shown.code} — what kind of change is this?`} isOpen onOpenChange={(open) => !open && onClose()}>
      <Form onSubmit={(e) => void submit(e)} aria-label={`Change ${shown.code}`}>
        {error && <Alert tone="error" title={error} />}
        <fieldset className={styles.choices}>
          <legend>Kind of change</legend>
          {CHOICES.map((c) => (
            <div key={c.value} className={styles.choice}>
              <input type="radio" id={`cc-${c.value}`} name="change_class" value={c.value} checked={choice === c.value} onChange={() => setChoice(c.value)} aria-describedby={`cc-${c.value}-d`} />
              <label htmlFor={`cc-${c.value}`}>{c.label}</label>
              <span id={`cc-${c.value}-d`} className={styles.help}>
                {c.help}
              </span>
            </div>
          ))}
        </fieldset>
        {choice === "correction" && <p className={styles.help}>Corrects the version in effect from {shown.effective_from_code}.</p>}
        {needsTerm && (
          <SelectField
            label="Effective from"
            value={term}
            onChange={setTerm}
            placeholder="Choose a term"
            options={later}
            isRequired
            description={choice === "revision" ? "Terms in sequence order, after the latest version." : "Terms in sequence order."}
          />
        )}
        {needsTexts && (
          <>
            <TextField label="Code" value={code} onChange={setCode} isRequired />
            {kind === "plo" && <TextField label="Title" value={title} onChange={setTitle} isRequired />}
            <TextField label="Description" value={description} onChange={setDescription} isRequired />
          </>
        )}
        {choice === "revision" && (
          <fieldset className={styles.choices}>
            <legend>Comparable with the previous version?</legend>
            {(["yes", "no"] as const).map((v) => (
              <div key={v} className={styles.choice}>
                <input type="radio" id={`cmp-${v}`} name="comparable" checked={comparable === v} onChange={() => setComparable(v)} required />
                <label htmlFor={`cmp-${v}`}>{v === "yes" ? "Yes" : "No"}</label>
              </div>
            ))}
            {comparable === "yes" && <TextField label="Justification" value={justification} onChange={setJustification} isRequired />}
          </fieldset>
        )}
        {kind === "clo" && choice === "revision" && (
          <Alert tone="info" title="Every program that maps this CLO, except the course's responsible program, will need to confirm its mapping. It will not count for them from this term until they do." />
        )}
        <p className={styles.help}>Results already finalized are not affected.</p>
        <div className={styles.actions}>
          <Button type="submit">Save</Button>
          <Button variant="secondary" onPress={onClose}>
            Cancel
          </Button>
        </div>
      </Form>
    </Modal>
  );
}

export { CHOICES as CHANGE_CHOICES };
export type { ChangeClass };
