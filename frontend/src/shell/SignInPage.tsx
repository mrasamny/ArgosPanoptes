import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { Navigate, useLocation, useNavigate } from "react-router";
import { api, setCsrfToken, toProblem } from "../api/client";
import { Alert, Button, TextField, usePageTitle } from "../ui";
import styles from "./pages.module.css";
import { SESSION_KEY, useSession } from "./session";

export function SignInPage() {
  usePageTitle("Sign in");
  const { data: session } = useSession();
  const client = useQueryClient();
  const navigate = useNavigate();
  const location = useLocation();
  const state = (location.state ?? {}) as { expired?: boolean; signedOut?: boolean; from?: string };
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (error) heading.current?.focus();
  }, [error]);

  // Arriving after a confirmed sign-out or an ended session: the cached session is stale.
  const ended = Boolean(state.signedOut || state.expired);
  useEffect(() => {
    if (ended) client.setQueryData(SESSION_KEY, null);
  }, [client, ended]);

  if (session && !ended) return <Navigate to={state.from ?? "/"} replace />;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setPending(true);
    setError(null);
    const { data, error: problem, response } = await api.POST("/api/v1/auth/login", { body: { username, password } });
    setPending(false);
    if (!data) {
      setPassword("");
      setError(toProblem(problem, response.status).detail ?? "Sign-in failed.");
      return;
    }
    setCsrfToken(data.csrf_token);
    client.setQueryData(SESSION_KEY, data);
    navigate(data.must_change_password ? "/account/password" : (state.from ?? "/"), { replace: true });
  }

  return (
    <div className={styles.signInPage}>
      <main className={styles.card} id="main">
        <p className={styles.brand}>Argos</p>
        <h1 ref={heading} tabIndex={-1}>
          Sign in
        </h1>
        {state.expired && !error && (
          <Alert tone="info" title="You were signed out">
            Your session ended for security. Sign in again to continue; saved work is kept.
          </Alert>
        )}
        {state.signedOut && !error && <Alert tone="success" title="You have signed out." />}
        {error && <Alert tone="error" title={error} />}
        <Form onSubmit={(e) => void submit(e)}>
          <TextField label="Username" name="username" autoComplete="username" value={username} onChange={setUsername} isRequired />
          <TextField
            label="Password"
            name="password"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={setPassword}
            isRequired
          />
          <Button type="submit" isDisabled={pending}>
            {pending ? "Signing in…" : "Sign in"}
          </Button>
        </Form>
      </main>
    </div>
  );
}
