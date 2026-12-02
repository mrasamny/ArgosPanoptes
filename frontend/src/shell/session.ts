import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback } from "react";
import { useNavigate } from "react-router";
import { ApiError, api, setCsrfToken, toProblem, type Session } from "../api/client";

export const SESSION_KEY = ["session"] as const;

/** The signed-in session, or null when signed out. Reading it also keeps the server
 * session active (the server records activity at most once a minute). */
export async function fetchSession(): Promise<Session | null> {
  const { data, error, response } = await api.GET("/api/v1/auth/session");
  if (response.status === 401) {
    setCsrfToken(null);
    return null;
  }
  if (error || !data) throw new ApiError(toProblem(error, response.status));
  setCsrfToken(data.csrf_token);
  return data;
}

export function useSession() {
  return useQuery({ queryKey: SESSION_KEY, queryFn: fetchSession, staleTime: 60_000, retry: false });
}

/** Signs out and moves to the sign-in page, which clears the cached session when it mounts.
 * Navigation runs as a transition, so clearing the session here first would let the
 * protected layout's own redirect replace this one and lose the "signed out" message. */
export function useSignOut() {
  const client = useQueryClient();
  const navigate = useNavigate();
  return useCallback(async () => {
    await api.POST("/api/v1/auth/logout");
    setCsrfToken(null);
    client.removeQueries({ predicate: (q) => q.queryKey[0] !== SESSION_KEY[0] });
    navigate("/sign-in", { state: { signedOut: true } });
  }, [client, navigate]);
}
