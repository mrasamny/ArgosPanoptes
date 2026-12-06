import { useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { useNavigate } from "react-router";
import { api, setCsrfToken, toProblem } from "../api/client";
import { Alert, Button, TextField, usePageTitle } from "../ui";
import adminStyles from "../admin/admin.module.css";
import styles from "./pages.module.css";
import { SESSION_KEY, useSession } from "./session";

/** Administrator TOTP (AC-02.4): enrol an authenticator, then prove a code. Until then the
 * session can do nothing else. */
export function TotpPage() {
  const { data: session } = useSession();
  const enrol = session?.totp_required === "enrol";
  usePageTitle(enrol ? "Set up two-step verification" : "Two-step verification");
  const client = useQueryClient();
  const navigate = useNavigate();
  const [secret, setSecret] = useState<{ secret: string; uri: string } | null>(null);
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function start() {
    setError(null);
    const { data, error: problem, response } = await api.POST("/api/v1/auth/totp/enrolment");
    if (!data) {
      setError(toProblem(problem, response.status).detail ?? "Enrolment could not start.");
      return;
    }
    setSecret({ secret: data.secret, uri: data.otpauth_uri });
  }

  async function verify(e: FormEvent) {
    e.preventDefault();
    setPending(true);
    setError(null);
    const { data, error: problem, response } = await api.POST("/api/v1/auth/totp", { body: { code } });
    setPending(false);
    setCode("");
    if (!data) {
      setError(toProblem(problem, response.status).detail ?? "The code was not accepted.");
      return;
    }
    setCsrfToken(data.csrf_token);
    client.setQueryData(SESSION_KEY, data);
    navigate("/", { replace: true });
  }

  const grouped = secret?.secret.match(/.{1,4}/g)?.join(" ");
  return (
    <div className={styles.narrow}>
      <h1>{enrol ? "Set up two-step verification" : "Two-step verification"}</h1>
      <p>Administrator accounts need a code from an authenticator app each time they sign in.</p>
      {error && <Alert tone="error" title={error} />}
      {enrol && !secret && (
        <>
          <p>Use an authenticator app on your phone, such as one your institution recommends.</p>
          <Button onPress={() => void start()}>Set up an authenticator</Button>
        </>
      )}
      {enrol && secret && (
        <section aria-labelledby="key-heading">
          <h2 id="key-heading">Add this key to your app</h2>
          <p>In your authenticator app, choose to enter a setup key, and type this key. It is shown only now.</p>
          <p className={adminStyles.secret} aria-label={`Setup key ${secret.secret.split("").join(" ")}`}>
            {grouped}
          </p>
          <details>
            <summary>Setup link (for apps that accept a link)</summary>
            <p className={adminStyles.pre}>{secret.uri}</p>
          </details>
        </section>
      )}
      {(!enrol || secret) && (
        <Form onSubmit={(e) => void verify(e)}>
          <TextField
            label="Six-digit code"
            inputMode="numeric"
            autoComplete="one-time-code"
            value={code}
            onChange={setCode}
            description="The code your authenticator app shows now."
            isRequired
          />
          <Button type="submit" isDisabled={pending}>
            {pending ? "Checking…" : "Verify"}
          </Button>
        </Form>
      )}
    </div>
  );
}
