import { useState } from "react";
import { useParams } from "react-router";
import { api } from "../api/client";
import { call, formatDateTime, problemText } from "../admin/data";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, usePageTitle } from "../ui";
import { useSnapshot } from "./data";
import { ExportButton } from "./ExportDialog";
import { ProgramBody } from "./ReportsPage";
import styles from "./reports.module.css";

/** A finalized program report (UI design §11.7): the report as it was finalized, with names
 * as they were then (AC-04.2), filtered for the viewer (BR-R09), and the reproduction check
 * (AC-28.2). */
export function SnapshotPage() {
  const id = Number(useParams().snapshot);
  const snapshot = useSnapshot(id);
  const s = snapshot.data;
  usePageTitle(s ? `Finalized report · ${s.period}` : "Finalized report");
  const [outcome, setOutcome] = useState("");
  const [check, setCheck] = useState<{ tone: "success" | "error"; text: string } | null>(null);

  async function reproduce() {
    setCheck(null);
    try {
      const r = await call(api.GET("/api/v1/reports/snapshots/{snapshot_id}/reproduction", { params: { path: { snapshot_id: id } } }));
      setCheck(
        r.reproduces
          ? { tone: "success", text: "Recalculated from its recorded versions: every result matches exactly." }
          : { tone: "error", text: `Recalculation differs in: ${r.differences.join(", ")}. Report this to an Administrator.` },
      );
    } catch (err) {
      setCheck({ tone: "error", text: problemText(err) });
    }
  }

  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Reports", to: "/reports" }, { label: s ? `Finalized report · ${s.period}` : "Finalized report" }]} />
      <h1>{s ? `Finalized program report · ${s.report.program} ${s.report.program_name} · ${s.period}` : "Finalized program report"}</h1>
      {snapshot.isError && <Alert tone="error" title={problemText(snapshot.error)} />}
      {s && (
        <>
          <p>
            Finalized {formatDateTime(s.finalized_at)} by {s.finalized_by} · methodology {s.methodology_version} · {s.units} {s.units === 1 ? "section" : "sections"}
            {s.report.program_status === "discontinued" && " · the program was discontinued when this was finalized"}
          </p>
          {s.reissued && <Alert tone="info" title={`Reissued: amended under the small-population rule.${s.reissue_note ? ` ${s.reissue_note}` : ""}`} />}
          <p className={styles.note}>This report cannot change. Names and values are shown as they were when it was finalized.</p>
          <p>
            <Button variant="secondary" onPress={() => void reproduce()}>
              Check that it reproduces
            </Button>
          </p>
          {check && <Alert tone={check.tone} title={check.text} />}
          <ProgramBody
            r={s.report}
            outcome={outcome}
            onOutcome={setOutcome}
            title={`Program report · ${s.report.program} ${s.report.program_name}`}
            findings={{ kind: "snapshot", snapshot: id, program: s.program_id }}
            actions={<ExportButton program={s.program_id} programLabel={`${s.report.program} ${s.report.program_name}`} snapshot={{ id, period: s.period }} />}
          />
        </>
      )}
    </>
  );
}
