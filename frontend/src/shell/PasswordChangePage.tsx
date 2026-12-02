import { useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Form } from "react-aria-components";
import { useNavigate } from "react-router";
import { api, setCsrfToken, toProblem } from "../api/client";
import { Alert, Button, TextField, usePageTitle } from "../ui";
import { Breadcrumb } from "./Layout";
import styles from "./pages.module.css";
import { SESSION_KEY, useSession } from "./session";

export function PasswordChangePage() {
  usePageTitle("Change password");
  const { data: session } = useSession();
  const client = useQueryClient();
  const navigate = useNavigate();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [repeat, setRepeat] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const mismatch = repeat.length > 0 && repeat !== next;

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (next !== repeat) return;
    setError(null);
    const { data, error: problem, response } = await api.POST("/api/v1/auth/password", {
      body: { current_password: current, new_password: next },
    });
    setCurrent("");
    setNext("");
    setRepeat("");
    if (!data) {
      setError(toProblem(problem, response.status).detail ?? "The password was not changed.");
      return;
    }
    setCsrfToken(data.csrf_token);
    client.setQueryData(SESSION_KEY, data);
    setDone(true);
  }

  return (
    <div className={styles.narrow}>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Change password" }]} />
      <h1>Change password</h1>
      {session?.must_change_password && !done && (
        <Alert tone="info" title="Choose a new password to continue">
          Your account requires a new password before you can use Argos.
        </Alert>
      )}
      {done && (
        <Alert tone="success" title="Your password was changed.">
          You were signed out everywhere else. <Button variant="quiet" onPress={() => navigate("/")}>Go to Home</Button>
        </Alert>
      )}
      {error && <Alert tone="error" title={error} />}
      <Form onSubmit={(e) => void submit(e)}>
        <TextField label="Current password" type="password" autoComplete="current-password" value={current} onChange={setCurrent} isRequired />
        <TextField
          label="New password"
          type="password"
          autoComplete="new-password"
          description="At least 12 characters. A long phrase works well; no symbol or digit rules."
          value={next}
          onChange={setNext}
          isRequired
        />
        <TextField
          label="Repeat the new password"
          type="password"
          autoComplete="new-password"
          value={repeat}
          onChange={setRepeat}
          errorMessage={mismatch ? "The passwords do not match." : undefined}
          isRequired
        />
        <Button type="submit" isDisabled={mismatch}>
          Change password
        </Button>
      </Form>
    </div>
  );
}
