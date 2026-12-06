import { useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { useParams } from "react-router";
import { api } from "../api/client";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, CheckboxField, Modal, SelectField, TextField, tableStyles, usePageTitle } from "../ui";
import styles from "./admin.module.css";
import { KEYS, call, formatDateTime, ifMatch, problemText, useInvalidate, usePrograms, useUnits, type Schemas, type UserDetail } from "./data";
import { roleLabel } from "./roles";

type Confirm = { title: string; body: string; action: () => Promise<unknown>; done: string } | null;

/** One user (UI design §10.2): details, sign-in controls, identities and roles. Every
 * change is audited by the server (AC-01.6, AC-34.1). */
export function UserDetailPage() {
  const id = Number(useParams().id);
  const user = useQuery({
    queryKey: KEYS.user(id),
    queryFn: () => call(api.GET("/api/v1/users/{user_id}", { params: { path: { user_id: id } } })),
  });
  usePageTitle(user.data ? user.data.display_name : "User");
  const invalidate = useInvalidate();
  const [message, setMessage] = useState<{ tone: "success" | "error"; text: string; secret?: string } | null>(null);
  const [confirm, setConfirm] = useState<Confirm>(null);

  async function run(action: () => Promise<unknown>, done: string, secret?: (r: unknown) => string) {
    setMessage(null);
    try {
      const result = await action();
      setMessage({ tone: "success", text: done, secret: secret?.(result) });
    } catch (err) {
      setMessage({ tone: "error", text: problemText(err) });
    } finally {
      await invalidate(KEYS.user(id), KEYS.users);
    }
  }

  if (user.isPending) return <p role="status">Loading…</p>;
  if (user.isError) return <Alert tone="error" title={problemText(user.error)} />;
  const u = user.data;
  const path = { params: { path: { user_id: id } } };
  const versioned = { params: { path: { user_id: id }, header: ifMatch(u.version) } };

  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Admin", to: "/admin" }, { label: "Users and roles", to: "/admin/users" }, { label: u.display_name }]} />
      <h1>{u.display_name}</h1>
      {message && (
        <Alert tone={message.tone} title={message.text}>
          {message.secret && (
            <p>
              One-time password (shown only now): <code className={styles.secret}>{message.secret}</code>
            </p>
          )}
        </Alert>
      )}
      {/* Keyed by version: the form restarts from the saved values after any change. */}
      <Details key={u.version} user={u} onSaved={(text) => setMessage({ tone: "success", text })} onError={(text) => setMessage({ tone: "error", text })} />

      <section className={styles.section} aria-labelledby="signin-heading">
        <h2 id="signin-heading">Sign-in</h2>
        <p>
          Status: <strong>{u.status === "active" ? "Active" : "Deactivated"}</strong>
          {u.is_break_glass && " · Break-glass Administrator"}
          {u.totp_enrolled && " · TOTP enrolled"}
        </p>
        <CheckboxField
          label="Local sign-in"
          checked={u.local_login_enabled}
          isDisabled={u.is_break_glass}
          description={u.is_break_glass ? "The break-glass Administrator always keeps local sign-in." : "Turning this off ends this user's local sessions only; OIDC sign-in still works."}
          onChange={(enabled) =>
            enabled
              ? void run(() => call(api.POST("/api/v1/users/{user_id}/sign-in-methods", { ...versioned, body: { method: "local", enabled } })), "Local sign-in is enabled.")
              : setConfirm({ title: "Turn off local sign-in?", body: "This ends this user's local sessions only. Their OIDC sign-in still works.", done: "Local sign-in is disabled.", action: () => call(api.POST("/api/v1/users/{user_id}/sign-in-methods", { ...versioned, body: { method: "local", enabled } })) })
          }
        />
        <CheckboxField
          label="OIDC sign-in"
          checked={u.oidc_login_enabled}
          description="Turning this off ends this user's OIDC sessions only; local sign-in, if enabled, still works."
          onChange={(enabled) =>
            enabled
              ? void run(() => call(api.POST("/api/v1/users/{user_id}/sign-in-methods", { ...versioned, body: { method: "oidc", enabled } })), "OIDC sign-in is enabled.")
              : setConfirm({ title: "Turn off OIDC sign-in?", body: "This ends this user's OIDC sessions only. Their local sign-in, if enabled, still works.", done: "OIDC sign-in is disabled.", action: () => call(api.POST("/api/v1/users/{user_id}/sign-in-methods", { ...versioned, body: { method: "oidc", enabled } })) })
          }
        />
        <div className={styles.actions}>
          <Button variant="secondary" onPress={() => setConfirm({ title: "Reset password?", body: "A one-time password is issued and every session of this user ends. They must choose a new password at their next sign-in.", done: "The password was reset.", action: () => call(api.POST("/api/v1/users/{user_id}/password-reset", path)) })}>
            Reset password
          </Button>
          {u.totp_enrolled && (
            <Button variant="secondary" onPress={() => setConfirm({ title: "Reset TOTP?", body: "The user's authenticator is removed and their sessions end. They enrol again at their next sign-in.", done: "TOTP was reset.", action: () => call(api.POST("/api/v1/users/{user_id}/totp-reset", path)) })}>
              Reset TOTP
            </Button>
          )}
          {u.status === "active" ? (
            !u.is_break_glass && (
              <Button variant="secondary" onPress={() => setConfirm({ title: `Deactivate ${u.display_name}?`, body: "All of this user's sessions end now, and both local and OIDC sign-in are refused until the account is reactivated.", done: "The user was deactivated.", action: () => call(api.POST("/api/v1/users/{user_id}/deactivate", versioned)) })}>
                Deactivate
              </Button>
            )
          ) : (
            <Button variant="secondary" onPress={() => void run(() => call(api.POST("/api/v1/users/{user_id}/reactivate", versioned)), "The user was reactivated.")}>
              Reactivate
            </Button>
          )}
        </div>
      </section>

      <Identities user={u} run={run} />
      <Roles user={u} run={run} />

      <Modal
        title={confirm?.title ?? ""}
        isOpen={confirm !== null}
        onOpenChange={(open) => !open && setConfirm(null)}
        role="alertdialog"
        actions={
          <>
            <Button variant="secondary" onPress={() => setConfirm(null)}>
              Cancel
            </Button>
            <Button
              onPress={() => {
                const c = confirm;
                setConfirm(null);
                if (c) void run(c.action, c.done, (r) => (r as { one_time_password?: string } | undefined)?.one_time_password ?? "");
              }}
            >
              Confirm
            </Button>
          </>
        }
      >
        <p>{confirm?.body}</p>
      </Modal>
    </>
  );
}

function Details({ user, onSaved, onError }: { user: UserDetail; onSaved: (t: string) => void; onError: (t: string) => void }) {
  const invalidate = useInvalidate();
  const [displayName, setDisplayName] = useState(user.display_name);
  const [username, setUsername] = useState(user.username);
  const [email, setEmail] = useState(user.email ?? "");

  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      await call(
        api.PATCH("/api/v1/users/{user_id}", {
          params: { path: { user_id: user.id }, header: ifMatch(user.version) },
          body: { display_name: displayName, username, email: email || null },
        }),
      );
      onSaved("The details were saved.");
    } catch (err) {
      onError(problemText(err));
    } finally {
      await invalidate(KEYS.user(user.id), KEYS.users);
    }
  }

  return (
    <section className={styles.section} aria-labelledby="details-heading">
      <h2 id="details-heading">Details</h2>
      <Form className={styles.form} onSubmit={(e) => void submit(e)}>
        <TextField label="Display name" value={displayName} onChange={setDisplayName} isRequired />
        <TextField label="Username" value={username} onChange={setUsername} autoComplete="off" isRequired />
        <TextField label="Email" type="email" value={email} onChange={setEmail} />
        <Button type="submit">Save details</Button>
      </Form>
    </section>
  );
}

type Run = (action: () => Promise<unknown>, done: string) => Promise<void>;

function Identities({ user, run }: { user: UserDetail; run: Run }) {
  const [issuer, setIssuer] = useState("");
  const [subject, setSubject] = useState("");
  return (
    <section className={styles.section} aria-labelledby="identities-heading">
      <h2 id="identities-heading">Linked identities</h2>
      {user.identities.length === 0 ? (
        <p>No external identity is linked.</p>
      ) : (
        <div className={tableStyles.wrap}>
          <table className={tableStyles.table}>
            <thead>
              <tr>
                <th scope="col">Issuer</th>
                <th scope="col">Subject</th>
                <th scope="col">Linked</th>
                <th scope="col">
                  <span className="visually-hidden">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {user.identities.map((i) => (
                <tr key={i.id}>
                  <td className={tableStyles.mono}>{i.issuer}</td>
                  <td className={tableStyles.mono}>{i.subject}</td>
                  <td>
                    {formatDateTime(i.linked_at)} ({i.link_method === "verified_email" ? "verified email" : "by an Administrator"})
                  </td>
                  <td>
                    <Button
                      variant="secondary"
                      aria-label={`Unlink identity ${i.subject}`}
                      onPress={() => void run(() => call(api.DELETE("/api/v1/users/{user_id}/identities/{identity_id}", { params: { path: { user_id: user.id, identity_id: i.id } } })), "The identity was unlinked. It can no longer sign in.")}
                    >
                      Unlink
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <Form
        className={styles.form}
        aria-labelledby="link-heading"
        onSubmit={(e) => {
          e.preventDefault();
          void run(() => call(api.POST("/api/v1/users/{user_id}/identities", { params: { path: { user_id: user.id } }, body: { issuer, subject } })), "The identity was linked.").then(() => {
            setIssuer("");
            setSubject("");
          });
        }}
      >
        <h3 id="link-heading">Link an identity</h3>
        <TextField label="Issuer" value={issuer} onChange={setIssuer} isRequired description="The provider's issuer URL, as in its ID tokens." />
        <TextField label="Subject" value={subject} onChange={setSubject} isRequired />
        <Button type="submit">Link identity</Button>
      </Form>
    </section>
  );
}

function Roles({ user, run }: { user: UserDetail; run: Run }) {
  const units = useUnits();
  const programs = usePrograms();
  const [role, setRole] = useState("director");
  const [access, setAccess] = useState("manage");
  const [scope, setScope] = useState("program");
  const [target, setTarget] = useState("");
  const accessOptions =
    role === "administrator" ? [{ value: "manage", label: "Manage" }] : role === "stakeholder" ? [{ value: "read", label: "Read" }] : [{ value: "manage", label: "Manage" }, { value: "read", label: "Read only" }];
  const scopeOptions =
    role === "administrator"
      ? [{ value: "institution", label: "Institution" }]
      : [
          { value: "institution", label: "Institution" },
          { value: "org_unit", label: "College or department" },
          { value: "program", label: "Program" },
        ];
  const effectiveAccess = accessOptions.some((o) => o.value === access) ? access : (accessOptions[0]?.value ?? "read");
  const effectiveScope = scopeOptions.some((o) => o.value === scope) ? scope : (scopeOptions[0]?.value ?? "institution");
  const targets =
    effectiveScope === "program"
      ? (programs.data ?? []).map((p) => ({ value: String(p.id), label: `${p.name} (${p.code})` }))
      : effectiveScope === "org_unit"
        ? (units.data ?? []).map((o) => ({ value: String(o.id), label: `${o.name} (${o.unit_type})` }))
        : [];

  return (
    <section className={styles.section} aria-labelledby="roles-heading">
      <h2 id="roles-heading">Role assignments</h2>
      <p>Changes apply to the user's next request.</p>
      {user.roles.length === 0 ? (
        <p>No role is assigned. {user.section_count > 0 && `The user teaches ${user.section_count} section(s).`}</p>
      ) : (
        <ul>
          {user.roles.map((r) => (
            <li key={r.id} className={styles.inline}>
              <span>{roleLabel(r)}</span>
              <Button variant="secondary" aria-label={`Remove ${roleLabel(r)}`} onPress={() => void run(() => call(api.DELETE("/api/v1/users/{user_id}/roles/{assignment_id}", { params: { path: { user_id: user.id, assignment_id: r.id } } })), "The role was removed.")}>
                Remove
              </Button>
            </li>
          ))}
        </ul>
      )}
      <Form
        className={styles.form}
        aria-labelledby="add-role-heading"
        onSubmit={(e) => {
          e.preventDefault();
          const body = {
            role: role as Schemas["RoleCreate"]["role"],
            access: effectiveAccess as Schemas["RoleCreate"]["access"],
            scope_type: effectiveScope as Schemas["RoleCreate"]["scope_type"],
            org_unit_id: effectiveScope === "org_unit" ? Number(target) : null,
            program_id: effectiveScope === "program" ? Number(target) : null,
          };
          void run(() => call(api.POST("/api/v1/users/{user_id}/roles", { params: { path: { user_id: user.id } }, body })), "The role was assigned.");
        }}
      >
        <h3 id="add-role-heading">Add a role</h3>
        <div className={styles.inline}>
          <SelectField label="Role" value={role} onChange={setRole} options={[{ value: "director", label: "Director" }, { value: "stakeholder", label: "Stakeholder" }, { value: "administrator", label: "Administrator" }]} />
          <SelectField label="Access" value={effectiveAccess} onChange={setAccess} options={accessOptions} />
          <SelectField label="Scope" value={effectiveScope} onChange={(v) => { setScope(v); setTarget(""); }} options={scopeOptions} />
          {effectiveScope !== "institution" && (
            <SelectField label={effectiveScope === "program" ? "Program" : "College or department"} value={target} onChange={setTarget} options={targets} placeholder="Choose…" isRequired />
          )}
        </div>
        <Button type="submit">Add role</Button>
      </Form>
    </section>
  );
}
