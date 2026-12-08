import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../api/client";
import { call, formatDateTime, problemText } from "../admin/data";
import { Alert, Button, Modal } from "../ui";
import { useReportPeriods, useSnapshots } from "./data";
import styles from "./reports.module.css";

type Source = { snapshot: number } | { period: number };

const key = (s: Source) => ("snapshot" in s ? `s${s.snapshot}` : `p${s.period}`);

/** "Export…" and its dialog (UI design §13; US-33). The package comes from a finalized
 * report or from the current preliminary results for a period, with the viewer's visibility
 * applied. The dialog says before download when the package is preliminary or carries
 * small-population detail (AC-33.2, AC-31.4). From a finalized report's page the source is
 * that report. */
export function ExportButton({ program, term, programLabel, snapshot }: { program: number; term?: number; programLabel: string; snapshot?: { id: number; period: string } }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <Button variant="secondary" onPress={() => setOpen(true)}>
        Export…
      </Button>
      {open && <ExportDialog program={program} term={term} programLabel={programLabel} snapshot={snapshot} onClose={() => setOpen(false)} />}
    </>
  );
}

function ExportDialog({ program, term, programLabel, snapshot, onClose }: { program: number; term?: number; programLabel: string; snapshot?: { id: number; period: string }; onClose: () => void }) {
  const periods = useReportPeriods();
  const snapshots = useSnapshots(program);
  const mine = (periods.data ?? []).filter((p) => p.term_id === term);
  const options: { source: Source; label: string }[] = snapshot
    ? [{ source: { snapshot: snapshot.id }, label: `Finalized report · ${snapshot.period}` }]
    : [
        ...(snapshots.data ?? [])
          .filter((s) => mine.some((p) => p.id === s.period_id))
          .map((s) => ({ source: { snapshot: s.id } as Source, label: `Finalized report · ${s.period} · ${formatDateTime(s.finalized_at)}` })),
        ...mine.map((p) => ({ source: { period: p.id } as Source, label: `Current preliminary results · ${p.name}` })),
      ];
  const [chosen, setChosen] = useState<string | null>(null);
  const source = options.find((o) => key(o.source) === chosen)?.source ?? options[0]?.source ?? null;
  const summary = useQuery({
    queryKey: ["exports", "summary", program, source ? key(source) : ""],
    enabled: source !== null,
    queryFn: () => call(api.GET("/api/v1/exports/programs/{program_id}/summary", { params: { path: { program_id: program }, query: source ?? {} } })),
  });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function download() {
    if (!source || !summary.data) return;
    setError(null);
    setBusy(true);
    try {
      const { data, error: problem } = await api.GET("/api/v1/exports/programs/{program_id}", { params: { path: { program_id: program }, query: source }, parseAs: "blob" });
      if (problem || !data) throw new Error(problemText(problem));
      const url = URL.createObjectURL(data as Blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = summary.data.filename;
      a.click();
      URL.revokeObjectURL(url);
      onClose();
    } catch {
      setError("The package could not be created. Try again.");
    } finally {
      setBusy(false);
    }
  }

  const s = summary.data;
  return (
    <Modal
      title={`Export · ${programLabel}`}
      isOpen
      onOpenChange={(o) => !o && onClose()}
      actions={
        <>
          <Button onPress={() => void download()} isDisabled={!s || busy}>
            Download ZIP
          </Button>
          <Button variant="secondary" onPress={onClose}>
            Cancel
          </Button>
        </>
      }
    >
      {options.length === 0 && periods.data && <p>To export, an Administrator first defines a period for this term.</p>}
      {options.length > 0 && (
        <fieldset className={styles.basis}>
          <legend>Source</legend>
          {options.map((o) => (
            <label key={key(o.source)}>
              <input type="radio" name="export-source" checked={source !== null && key(o.source) === key(source)} onChange={() => setChosen(key(o.source))} />
              {o.label}
            </label>
          ))}
        </fieldset>
      )}
      <p>Contents: a Markdown report and CSV files (PLO results, course-level CLO results, contributions, distributions, findings).</p>
      <p className={styles.note}>Your view applies: values hidden from you are hidden in the export.</p>
      {summary.isError && <Alert tone="error" title={problemText(summary.error)} />}
      {s?.preliminary && <Alert tone="info" title="Preliminary: every file is labelled preliminary. These results are not official." />}
      {s?.small_population && <Alert tone="warning" title="Contains small-population detail — restricted distribution. Every file carries this label; share it only with people entitled to full detail." />}
      {error && <Alert tone="error" title={error} />}
      <p className={styles.note}>To use it in Watermark, paste from the Markdown report or upload the CSV files.</p>
    </Modal>
  );
}
