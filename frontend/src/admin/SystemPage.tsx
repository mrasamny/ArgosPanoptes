import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router";
import { api } from "../api/client";
import { CORRECTION_TEXT } from "../assessments/CorrectionDialog";
import { Breadcrumb } from "../shell/Layout";
import { Alert, tableStyles, usePageTitle } from "../ui";
import styles from "./admin.module.css";
import { call, formatDateTime, problemText } from "./data";

const MODE: Record<string, string> = {
  pull: "Off-server copies: the staging server pulls the purge ledger about every 15 minutes and the encrypted backups nightly, and returns a signed receipt (D-100).",
  local_only:
    "Local-only: backups and the purge ledger stay on this server until the staging pull is working (D-100). Until then, a loss of the server loses all data.",
};

/** S-25 System status (UI design §10.8; architecture §9.1, §17.4): the backup mode, staging's
 * last receipt, the purge ledger, corrections not yet recorded, the last startup's replay and
 * the local backups. Read-only; for Administrators. */
export function SystemPage() {
  usePageTitle("System status");
  const status = useQuery({ queryKey: ["admin", "system"], queryFn: () => call(api.GET("/api/v1/admin/system")), refetchInterval: 60_000 });
  const s = status.data;
  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Admin", to: "/admin" }, { label: "System status" }]} />
      <h1>System status</h1>
      {status.isError && <Alert tone="error" title={problemText(status.error)} />}
      {s && (
        <>
          <section className={styles.section} aria-labelledby="attention-heading">
            <h2 id="attention-heading">Attention</h2>
            {s.alerts.length === 0 ? (
              <p>Nothing needs attention.</p>
            ) : (
              <ul>
                {s.alerts.map((a) => (
                  <li key={a}>
                    <Alert tone="warning" title={a} />
                  </li>
                ))}
              </ul>
            )}
          </section>

          {s.configured && (
            <>
              <section className={styles.section} aria-labelledby="backups-heading">
                <h2 id="backups-heading">Backups</h2>
                <p>{MODE[s.mode ?? ""] ?? s.mode}</p>
                <dl className={styles.dl}>
                  {s.mode === "pull" && (
                    <>
                      <dt>Last staging receipt</dt>
                      <dd>
                        {s.receipt
                          ? `Received ${s.receipt.accepted_at ? formatDateTime(s.receipt.accepted_at) : "—"}; covers ledger record ${s.receipt.seq}`
                          : "None received yet"}
                      </dd>
                      <dt>Newest backup held on staging</dt>
                      <dd>{s.receipt?.last_backup ?? "—"}</dd>
                      {s.receipt_rejected && (
                        <>
                          <dt>Last receipt refused</dt>
                          <dd>
                            {s.receipt_rejected.at}: {s.receipt_rejected.reason}
                          </dd>
                        </>
                      )}
                    </>
                  )}
                  <dt>Newest local backup</dt>
                  <dd>
                    {s.backups?.latest ? `${s.backups.latest} (${s.backups.latest_at ? formatDateTime(s.backups.latest_at) : "—"}); ${s.backups.count} kept` : "None found"}
                  </dd>
                </dl>
              </section>

              <section className={styles.section} aria-labelledby="ledger-heading">
                <h2 id="ledger-heading">Purge ledger</h2>
                <dl className={styles.dl}>
                  <dt>Records</dt>
                  <dd>{s.ledger ? `${s.ledger.records} (latest ${s.ledger.head})` : "—"}</dd>
                  <dt>Mirror on the backup volume</dt>
                  <dd>{s.ledger?.mirror_complete ? "Complete" : "Incomplete"}</dd>
                  <dt>Last startup</dt>
                  <dd>
                    {s.startup
                      ? `${s.startup.at}: users ${s.startup.open ? "admitted" : `not admitted (${s.startup.reason ?? "no reason recorded"})`}${s.startup.restore ? ", after a restore" : ""}; ${s.startup.purges_completed} purge(s) completed by replay, ${s.startup.purges_waiting} waiting`
                      : "—"}
                  </dd>
                </dl>
              </section>

              <section className={styles.section} aria-labelledby="corrections-heading">
                <h2 id="corrections-heading">Corrections not yet recorded ({s.corrections.length})</h2>
                {s.corrections.length === 0 ? (
                  <p>None.</p>
                ) : (
                  <div className={tableStyles.wrap}>
                    <table className={tableStyles.table}>
                      <caption>Sections held while their correction is recorded</caption>
                      <thead>
                        <tr>
                          <th scope="col">Section</th>
                          <th scope="col">Term</th>
                          <th scope="col">Requested</th>
                          <th scope="col">State</th>
                        </tr>
                      </thead>
                      <tbody>
                        {s.corrections.map((c) => (
                          <tr key={c.unit_id}>
                            <th scope="row">
                              <Link to={`/assessments/${c.unit_id}`}>{c.label}</Link>
                            </th>
                            <td>{c.term_name}</td>
                            <td>{formatDateTime(c.requested_at)}</td>
                            <td>
                              {CORRECTION_TEXT[c.state]?.text ?? c.state}
                              {c.alert ? " Overdue." : ""}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            </>
          )}
        </>
      )}
    </>
  );
}
