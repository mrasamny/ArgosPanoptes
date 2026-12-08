import { useState } from "react";
import { api } from "../api/client";
import { call, problemText } from "../admin/data";
import { Alert, Button, Modal, TextField } from "../ui";

/** What the server reports after a correction, by state (UI design §7.5). The screen never
 * infers the backup mode or the state itself. */
export const CORRECTION_TEXT: Record<string, { title: string; text: string }> = {
  awaiting_receipt: {
    title: "Correction not yet recorded",
    text: "The section is hidden from all results. The correction is protected once the off-server copy is confirmed, normally within 15 minutes.",
  },
  awaiting_local_write: {
    title: "Correction not yet recorded",
    text: "The section is hidden from all results. The correction could not be recorded on this server yet; an Administrator has been alerted.",
  },
  recorded: {
    title: "Correction recorded",
    text: "The section's evidence has been removed.",
  },
};

/** The dedicated confirmation for a correction showing fewer than 5 eligible students on a
 * section with saved evidence (BR-R08; UI design §6.9). Typing the section's name prevents
 * an accidental click (UI-07). */
export function CorrectionDialog({
  unitId,
  unitLabel,
  names,
  onDone,
  onCancel,
}: {
  unitId: number;
  unitLabel: string;
  names: string[];
  onDone: (message: string) => void;
  onCancel: () => void;
}) {
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const matches = typed.trim() === unitLabel;

  async function confirm() {
    setBusy(true);
    setError(null);
    try {
      const result = await call(
        api.POST("/api/v1/units/{unit_id}/corrections", {
          params: { path: { unit_id: unitId } },
          body: { instrument_names: names, confirmation: typed.trim() },
        }),
      );
      const shown = CORRECTION_TEXT[result.state ?? ""] ?? CORRECTION_TEXT.awaiting_local_write;
      onDone(shown ? `${shown.title}. ${shown.text}` : "The correction was sent.");
    } catch (err) {
      setError(problemText(err));
      setBusy(false);
    }
  }

  return (
    <Modal
      title="This correction shows fewer than 5 eligible students."
      role="alertdialog"
      isOpen
      isDismissable={!busy}
      onOpenChange={(open) => !open && onCancel()}
      actions={
        <>
          <Button variant="quiet" onPress={onCancel} isDisabled={busy}>
            Cancel
          </Button>
          <Button onPress={() => void confirm()} isDisabled={!matches || busy}>
            Remove evidence
          </Button>
        </>
      }
    >
      <p>
        All evidence for {unitLabel}, in every version, will be permanently removed, and finalized program reports that included it will be reissued without it. Findings recorded on
        this section will be deleted, and findings that cover it will have their text removed for their authors to rewrite. This cannot be undone.
      </p>
      {error && <Alert tone="error" title={error} />}
      <TextField label={`Type ${unitLabel} to confirm`} value={typed} onChange={setTyped} autoComplete="off" />
    </Modal>
  );
}
