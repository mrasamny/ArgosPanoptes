import { useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { api } from "../api/client";
import { call, problemText } from "../admin/data";
import { Alert, Button, Modal, TextField } from "../ui";
import styles from "../curriculum/curriculum.module.css";

/** Assign an instructor (UI design §10.1): search existing accounts by name or username,
 * and below the results, create an instructor account (AC-01.2). The reduced form has no
 * role, scope, sign-in, linking, reset or deactivation controls. */
export function InstructorDialog({ sectionId, sectionName, onClose, onDone }: { sectionId: number; sectionName: string; onClose: () => void; onDone: (text: string) => void }) {
  const [q, setQ] = useState("");
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [created, setCreated] = useState<{ username: string; one_time_password: string } | null>(null);
  const results = useQuery({
    queryKey: ["instructors", q],
    enabled: q.trim().length >= 2,
    queryFn: () => call(api.GET("/api/v1/instructors", { params: { query: { q: q.trim() } } })),
  });

  async function assign(userId: number, name: string) {
    setError(null);
    try {
      await call(api.POST("/api/v1/sections/{section_id}/instructors", { params: { path: { section_id: sectionId } }, body: { user_id: userId } }));
      onDone(`${name} was assigned to ${sectionName}.`);
    } catch (err) {
      setError(problemText(err));
    }
  }

  if (created) {
    return (
      <Modal
        title="Instructor account created"
        isOpen
        isDismissable={false}
        onOpenChange={(open) => !open && onDone(`${created.username} was created and assigned to ${sectionName}.`)}
        actions={<Button onPress={() => onDone(`${created.username} was created and assigned to ${sectionName}.`)}>Done</Button>}
      >
        <p>
          Give <strong>{created.username}</strong> this one-time password. It is shown only now; they must change it at first sign-in.
        </p>
        <p className={styles.help}>One-time password (shown only now):</p>
        <p>
          <code>{created.one_time_password}</code>
        </p>
      </Modal>
    );
  }

  return (
    <Modal title={`Assign an instructor to ${sectionName}`} isOpen onOpenChange={(open) => !open && onClose()}>
      {error && <Alert tone="error" title={error} />}
      {!creating ? (
        <>
          <TextField label="Search by name or username" value={q} onChange={setQ} description="At least two characters." />
          {results.data && results.data.length === 0 && <p>No active account matches.</p>}
          {results.data && results.data.length > 0 && (
            <ul aria-label="Matching accounts">
              {results.data.map((p) => (
                <li key={p.id} className={styles.actions}>
                  <span>
                    {p.display_name} ({p.username})
                  </span>
                  <Button variant="secondary" aria-label={`Assign ${p.display_name}`} onPress={() => void assign(p.id, p.display_name)}>
                    Assign
                  </Button>
                </li>
              ))}
            </ul>
          )}
          <div className={styles.actions}>
            <Button variant="secondary" onPress={() => setCreating(true)}>
              Create instructor account
            </Button>
            <Button variant="secondary" onPress={onClose}>
              Cancel
            </Button>
          </div>
        </>
      ) : (
        <CreateInstructor sectionIds={[sectionId]} onError={setError} onCreated={setCreated} onCancel={() => setCreating(false)} />
      )}
    </Modal>
  );
}

export function CreateInstructor({
  sectionIds,
  onError,
  onCreated,
  onCancel,
  children,
}: {
  sectionIds: number[];
  onError: (e: string | null) => void;
  onCreated: (c: { username: string; one_time_password: string }) => void;
  onCancel: () => void;
  children?: React.ReactNode;
}) {
  const [form, setForm] = useState({ display_name: "", username: "", email: "" });
  const set = (key: keyof typeof form) => (value: string) => setForm((f) => ({ ...f, [key]: value }));

  async function submit(e: FormEvent) {
    e.preventDefault();
    onError(null);
    try {
      const r = await call(
        api.POST("/api/v1/instructors", {
          body: { display_name: form.display_name, username: form.username, email: form.email.trim() || null, section_ids: sectionIds },
        }),
      );
      onCreated({ username: r.username, one_time_password: r.one_time_password });
    } catch (err) {
      onError(problemText(err));
    }
  }

  return (
    <Form onSubmit={(e) => void submit(e)} aria-label="Create instructor account">
      <TextField label="Display name" value={form.display_name} onChange={set("display_name")} isRequired />
      <TextField label="Username" value={form.username} onChange={set("username")} isRequired />
      <TextField label="Email" type="email" value={form.email} onChange={set("email")} description="Optional. With single sign-on, a verified email can link their account." />
      {children}
      <p className={styles.help}>The account has access to the assigned sections only. A one-time password is shown once.</p>
      <div className={styles.actions}>
        <Button type="submit" isDisabled={sectionIds.length === 0}>
          Create and assign
        </Button>
        <Button variant="secondary" onPress={onCancel}>
          Back
        </Button>
      </div>
    </Form>
  );
}
