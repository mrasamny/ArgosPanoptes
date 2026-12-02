import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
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

/**
 * Idle warning (SC 2.2.1 met for the idle limit): activity anywhere in the page resets
 * the timer, by reaching the server at most once a minute. The 12-hour absolute limit
 * cannot be extended (documented exception, D-109); a banner warns 15 minutes ahead.
 */
export function SessionTimeout({ session, onExpired }: { session: Session; onExpired: () => void }) {
  const client = useQueryClient();
  const idleMs = session.idle_timeout_seconds * 1000;
  const lastServerTouch = useRef(0);
  const lastActivity = useRef(0);
  const [touchedAt, setTouchedAt] = useState(() => Date.now());
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    lastServerTouch.current = touchedAt;
    if (lastActivity.current === 0) lastActivity.current = touchedAt;
  }, [touchedAt]);

  useEffect(() => {
    const mark = () => {
      lastActivity.current = Date.now();
    };
    const events = ["pointerdown", "keydown", "input", "wheel", "touchstart"] as const;
    events.forEach((e) => window.addEventListener(e, mark, { passive: true }));
    return () => events.forEach((e) => window.removeEventListener(e, mark));
  }, []);

  useEffect(() => {
    const touch = async () => {
      lastServerTouch.current = Date.now();
      setTouchedAt(lastServerTouch.current);
      const fresh = await fetchSession();
      client.setQueryData(SESSION_KEY, fresh);
      if (!fresh) onExpired();
    };
    const id = window.setInterval(() => {
      const t = Date.now();
      setNow(t);
      const idleDeadline = lastServerTouch.current + idleMs;
      if (t >= idleDeadline) {
        onExpired();
        return;
      }
      const active = lastActivity.current > lastServerTouch.current;
      const warning = idleDeadline - t <= WARN_IDLE_MS;
      if (active && !warning && t - lastServerTouch.current >= PING_INTERVAL_MS) void touch();
    }, TICK_MS);
    return () => window.clearInterval(id);
  }, [client, idleMs, onExpired]);

  const idleRemaining = touchedAt + idleMs - now;
  const absoluteRemaining = new Date(session.absolute_expires_at).getTime() - now;
  const showIdleWarning = idleRemaining <= WARN_IDLE_MS && idleRemaining < absoluteRemaining;

  const stay = async () => {
    lastServerTouch.current = Date.now();
    lastActivity.current = lastServerTouch.current;
    setTouchedAt(lastServerTouch.current);
    const fresh = await fetchSession();
    client.setQueryData(SESSION_KEY, fresh);
    setNow(Date.now());
    if (!fresh) onExpired();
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
        <p>You will be signed out in {format(idleRemaining)} for security.</p>
      </Modal>
    </>
  );
}
