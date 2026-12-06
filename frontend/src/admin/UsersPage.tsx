import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { Link } from "react-router";
import { api } from "../api/client";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, SelectField, TextField, tableStyles, usePageTitle } from "../ui";
import styles from "./admin.module.css";
import { KEYS, call, problemText, useInvalidate, type UserItem } from "./data";
import { roleLabel } from "./roles";

const PAGE = 25;

function rolesText(user: UserItem) {
  const parts = user.roles.map(roleLabel);
  if (user.section_count > 0) parts.push(`Instructor (${user.section_count} section${user.section_count === 1 ? "" : "s"})`);
  return parts.length ? parts.join("; ") : "No role or section";
}

/** S-19 Users and roles (UI design §10.2). There is no self-registration: accounts are
 * created here (AC-01.5). */
export function UsersPage() {
  usePageTitle("Users and roles");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [offset, setOffset] = useState(0);
  const query = { search: search || undefined, status: (status || undefined) as "active" | "deactivated" | undefined, limit: PAGE, offset };
  const users = useQuery({
    queryKey: [...KEYS.users, query],
    queryFn: () => call(api.GET("/api/v1/users", { params: { query } })),
    placeholderData: keepPreviousData,
  });

  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Admin", to: "/admin" }, { label: "Users and roles" }]} />
      <h1>Users and roles</h1>
      <AddUser />
      <div className={styles.toolbar} role="search">
        <TextField label="Search by name, username or email" value={search} onChange={(v) => { setSearch(v); setOffset(0); }} />
        <SelectField
          label="Status"
          value={status}
          onChange={(v) => { setStatus(v); setOffset(0); }}
          placeholder="Any status"
          options={[{ value: "active", label: "Active" }, { value: "deactivated", label: "Deactivated" }]}
        />
      </div>
      {users.isError && <Alert tone="error" title={problemText(users.error)} />}
      {users.data && (
        <>
          <div className={tableStyles.wrap}>
            <table className={tableStyles.table}>
              <caption>
                {users.data.total} user{users.data.total === 1 ? "" : "s"}
              </caption>
              <thead>
                <tr>
                  <th scope="col">Name</th>
                  <th scope="col">Username</th>
                  <th scope="col">Roles</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                {users.data.items.map((u) => (
                  <tr key={u.id}>
                    <th scope="row">
                      <Link to={`/admin/users/${u.id}`}>{u.display_name}</Link>
                    </th>
                    <td>{u.username}</td>
                    <td>{rolesText(u)}</td>
                    <td>{u.status === "active" ? "Active" : "Deactivated"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className={styles.actions}>
            <Button variant="secondary" isDisabled={offset === 0} onPress={() => setOffset(Math.max(0, offset - PAGE))}>
              Previous page
            </Button>
            <Button variant="secondary" isDisabled={offset + PAGE >= users.data.total} onPress={() => setOffset(offset + PAGE)}>
              Next page
            </Button>
          </div>
        </>
      )}
    </>
  );
}

function AddUser() {
  const invalidate = useInvalidate();
  const [open, setOpen] = useState(false);
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [created, setCreated] = useState<{ id: number; name: string; password: string } | null>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const user = await call(api.POST("/api/v1/users", { body: { username, display_name: displayName, email: email || null } }));
      setCreated({ id: user.id, name: user.display_name, password: user.one_time_password });
      setUsername("");
      setDisplayName("");
      setEmail("");
      setOpen(false);
      await invalidate(KEYS.users);
    } catch (err) {
      setError(problemText(err));
    }
  }

  return (
    <>
      {created && (
        <Alert tone="success" title={`${created.name} was created.`}>
          <p>
            One-time password (shown only now): <code className={styles.secret}>{created.password}</code>
          </p>
          <p>
            Give it to the user privately. They must choose a new password at first sign-in.{" "}
            <Link to={`/admin/users/${created.id}`}>Assign roles</Link>
          </p>
        </Alert>
      )}
      {!open && (
        <p>
          <Button onPress={() => { setOpen(true); setCreated(null); }}>Add user</Button>
        </p>
      )}
      {open && (
        <Form className={styles.form} onSubmit={(e) => void submit(e)} aria-labelledby="add-user-heading">
          <h2 id="add-user-heading">Add user</h2>
          {error && <Alert tone="error" title={error} />}
          <TextField label="Display name" value={displayName} onChange={setDisplayName} isRequired />
          <TextField label="Username" value={username} onChange={setUsername} autoComplete="off" isRequired />
          <TextField label="Email (optional)" type="email" value={email} onChange={setEmail} description="Used for OIDC email linking when it is enabled." />
          <div className={styles.actions}>
            <Button type="submit">Create user</Button>
            <Button variant="secondary" onPress={() => setOpen(false)}>
              Cancel
            </Button>
          </div>
        </Form>
      )}
    </>
  );
}
