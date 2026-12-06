import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { api } from "../api/client";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, SelectField, TextField, tableStyles, usePageTitle } from "../ui";
import styles from "./admin.module.css";
import { KEYS, call, formatDateTime, problemText, type AuditEvent } from "./data";

const PAGE = 50;

interface Criteria {
  occurred_from?: string;
  occurred_to?: string;
  action?: string;
  entity_type?: string;
  entity_id?: string;
  actor_user_id?: number;
}

/** S-24 Audit log (UI design §10.8; AC-34.3): search by date range, user, action and entity;
 * each event expands to its previous and new values. Free text appears only as "changed". */
export function AuditPage() {
  usePageTitle("Audit log");
  const [draft, setDraft] = useState({ from: "", to: "", action: "", entityType: "", entityId: "", actor: "" });
  const [criteria, setCriteria] = useState<Criteria>({});
  const [offset, setOffset] = useState(0);
  const query = { ...criteria, limit: PAGE, offset };
  const events = useQuery({
    queryKey: [...KEYS.audit, query],
    queryFn: () => call(api.GET("/api/v1/audit", { params: { query } })),
    placeholderData: keepPreviousData,
  });
  const set = (key: keyof typeof draft) => (v: string) => setDraft((d) => ({ ...d, [key]: v }));

  function search(e: FormEvent) {
    e.preventDefault();
    setOffset(0);
    setCriteria({
      occurred_from: draft.from || undefined,
      occurred_to: draft.to || undefined,
      action: draft.action || undefined,
      entity_type: draft.entityType || undefined,
      entity_id: draft.entityId || undefined,
      actor_user_id: draft.actor ? Number(draft.actor) : undefined,
    });
  }

  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Admin", to: "/admin" }, { label: "Audit log" }]} />
      <h1>Audit log</h1>
      <Form className={styles.form} role="search" aria-label="Search the audit log" onSubmit={search}>
        <div className={styles.inline}>
          <TextField label="From date" type="date" value={draft.from} onChange={set("from")} />
          <TextField label="To date (inclusive)" type="date" value={draft.to} onChange={set("to")} />
        </div>
        <div className={styles.inline}>
          <SelectField label="Action" value={draft.action} onChange={set("action")} placeholder="Any action" options={(events.data?.actions ?? []).map((a) => ({ value: a, label: a }))} />
          <TextField label="User ID" inputMode="numeric" value={draft.actor} onChange={set("actor")} />
        </div>
        <div className={styles.inline}>
          <TextField label="Entity type" value={draft.entityType} onChange={set("entityType")} description="For example user_account, program, term, setting." />
          <TextField label="Entity ID" value={draft.entityId} onChange={set("entityId")} />
        </div>
        <Button type="submit">Search</Button>
      </Form>
      {events.isError && <Alert tone="error" title={problemText(events.error)} />}
      {events.data && (
        <>
          <div className={tableStyles.wrap}>
            <table className={tableStyles.table}>
              <caption>
                {events.data.total} event{events.data.total === 1 ? "" : "s"}, newest first
              </caption>
              <thead>
                <tr>
                  <th scope="col">When</th>
                  <th scope="col">Who</th>
                  <th scope="col">Action</th>
                  <th scope="col">Entity</th>
                  <th scope="col">Details</th>
                </tr>
              </thead>
              <tbody>
                {events.data.items.map((e) => (
                  <tr key={e.id}>
                    <td>{formatDateTime(e.occurred_at)}</td>
                    <td>{who(e)}</td>
                    <td>{e.action}</td>
                    <td>
                      {e.entity_type} {e.entity_id}
                    </td>
                    <td>
                      <Values event={e} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className={styles.actions}>
            <Button variant="secondary" isDisabled={offset === 0} onPress={() => setOffset(Math.max(0, offset - PAGE))}>
              Previous page
            </Button>
            <Button variant="secondary" isDisabled={offset + PAGE >= events.data.total} onPress={() => setOffset(offset + PAGE)}>
              Next page
            </Button>
          </div>
        </>
      )}
    </>
  );
}

function who(e: AuditEvent) {
  if (e.actor_kind === "user") return `${e.actor_name ?? "User"} (${e.actor_user_id}${e.auth_method ? `, ${e.auth_method}` : ""})`;
  return e.actor_kind === "system" ? "System" : "Anonymous";
}

function Values({ event }: { event: AuditEvent }) {
  if (event.previous_values == null && event.new_values == null && !event.revision_no) return <span className={tableStyles.muted}>—</span>;
  return (
    <details>
      <summary>Show values</summary>
      <dl className={styles.dl}>
        {event.revision_no != null && (
          <>
            <dt>Revision</dt>
            <dd>{event.revision_no}</dd>
          </>
        )}
        {event.previous_values != null && (
          <>
            <dt>Previous</dt>
            <dd>
              <pre className={styles.pre}>{JSON.stringify(event.previous_values, null, 2)}</pre>
            </dd>
          </>
        )}
        {event.new_values != null && (
          <>
            <dt>New</dt>
            <dd>
              <pre className={styles.pre}>{JSON.stringify(event.new_values, null, 2)}</pre>
            </dd>
          </>
        )}
      </dl>
    </details>
  );
}
