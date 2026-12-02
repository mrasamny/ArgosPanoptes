import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useRef, useState } from "react";
import type { Session } from "../api/client";
import { Alert, Button, Modal } from "../ui";
import { SESSION_KEY, fetchSession } from "./session";

const WARN_IDLE_MS = 2 * 60_000; // UI design §15.3: warn two minutes before the idle limit
const WARN_ABSOLUTE_MS = 15 * 60_000; // and fifteen minutes before the 12-hour limit
const PING_INTERVAL_MS = 60_000;
const TICK_MS = 1_000;

function format(ms: number) {
  const total = Math.max(0, Math.ceil(ms / 1000));
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
}

export const RENEW_FAILED = "Argos could not be reached, so your session has not been extended. Try again.";

/**
 * Idle warning (SC 2.2.1 met for the idle limit): activity anywhere in the page renews the
 * session by reaching the server at most once a minute. The 12-hour absolute limit cannot be
 * extended (documented exception, D-109); a banner warns 15 minutes ahead.
 *
 * The idle deadline shown is the one the server reports (`idle_expires_at`) and changes only
 * when a renewal succeeds, so a failed request never looks like an extension (REV-028 I0-002).
 */
export function SessionTimeout({ session, onExpired }: { session: Session; onExpired: () => void }) {
  const client = useQueryClient();
  const idleDeadline = new Date(session.idle_expires_at).getTime();
  const deadline = useRef(idleDeadline);
  const lastAttempt = useRef(0);
  const lastActivity = useRef(0);
  const inFlight = useRef(false);
  const [renewFailed, setRenewFailed] = useState(false);
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    deadline.current = idleDeadline;
  }, [idleDeadline]);

  useEffect(() => {
    // The session was just read from the server; the next renewal waits a minute.
    lastAttempt.current = Date.now();
    const mark = () => {
      lastActivity.current = Date.now();
    };
    const events = ["pointerdown", "keydown", "input", "wheel", "touchstart"] as const;
    events.forEach((e) => window.addEventListener(e, mark, { passive: true }));
    return () => events.forEach((e) => window.removeEventListener(e, mark));
  }, []);

  /** Asks the server to record activity. True only when the server confirms the session;
   * the new deadline then arrives with the session. */
  const renew = useCallback(async (): Promise<boolean> => {
    if (inFlight.current) return false;
    inFlight.current = true;
    lastAttempt.current = Date.now();
    try {
      const fresh = await fetchSession();
      if (!fresh) {
        onExpired();
        return false;
      }
      client.setQueryData(SESSION_KEY, fresh);
      setRenewFailed(false);
      return true;
    } catch {
      setRenewFailed(true);
      return false;
    } finally {
      inFlight.current = false;
    }
  }, [client, onExpired]);

  useEffect(() => {
    const id = window.setInterval(() => {
      const t = Date.now();
      setNow(t);
      if (t >= deadline.current) {
        onExpired();
        return;
      }
      const active = lastActivity.current > lastAttempt.current;
      const warning = deadline.current - t <= WARN_IDLE_MS;
      if (active && !warning && t - lastAttempt.current >= PING_INTERVAL_MS) void renew();
    }, TICK_MS);
    return () => window.clearInterval(id);
  }, [onExpired, renew]);

  const idleRemaining = idleDeadline - now;
  const absoluteRemaining = new Date(session.absolute_expires_at).getTime() - now;
  const showIdleWarning = idleRemaining <= WARN_IDLE_MS && idleRemaining < absoluteRemaining;

  const stay = async () => {
    lastActivity.current = Date.now();
    await renew();
    setNow(Date.now());
  };

  return (
    <>
      {absoluteRemaining <= WARN_ABSOLUTE_MS && (
        <Alert tone="warning" title="Your session ends soon">
          For security, sessions last at most 12 hours. You will be signed out in{" "}
          {format(absoluteRemaining)}. Saved work is kept; an import in progress must be chosen again.
        </Alert>
      )}
      <Modal
        title="Still there?"
        isOpen={showIdleWarning}
        isDismissable={false}
        role="alertdialog"
        actions={
          <Button autoFocus onPress={() => void stay()}>
            Stay signed in
          </Button>
        }
      >
        {renewFailed && <Alert tone="error" title={RENEW_FAILED} />}
        <p>You will be signed out in {format(idleRemaining)} for security.</p>
      </Modal>
    </>
  );
}
