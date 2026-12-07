import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { call, type Schemas } from "../admin/data";

export type WorkflowState = Schemas["WorkflowState"];
export type QueueItem = Schemas["QueueItem"];
export type Task = Schemas["Task"];

export const WKEYS = {
  all: ["workflow"] as const,
  unit: (id: number) => ["workflow", "unit", id] as const,
  queue: (term: number) => ["workflow", "queue", term] as const,
  tasks: ["workflow", "tasks"] as const,
};

const unitPath = (id: number) => ({ params: { path: { unit_id: id } } });

export function useWorkflow(id: number) {
  return useQuery({ queryKey: WKEYS.unit(id), queryFn: () => call(api.GET("/api/v1/units/{unit_id}/workflow", unitPath(id))) });
}

/** The review queue: one term with its sessions, or every open term (null). */
export function useReviewQueue(term: number | null) {
  return useQuery({
    queryKey: WKEYS.queue(term ?? 0),
    queryFn: () => call(api.GET("/api/v1/assessments/review", { params: { query: term === null ? {} : { term } } })),
  });
}

export function useTasks() {
  return useQuery({ queryKey: WKEYS.tasks, queryFn: () => call(api.GET("/api/v1/tasks")) });
}

export const submitUnit = (id: number, note: string) => call(api.POST("/api/v1/units/{unit_id}/submit", { ...unitPath(id), body: { note: note.trim() || null } }));
export const returnUnit = (id: number, comment: string) => call(api.POST("/api/v1/units/{unit_id}/return", { ...unitPath(id), body: { comment } }));
export const finalizeUnit = (id: number) => call(api.POST("/api/v1/units/{unit_id}/finalize", unitPath(id)));
export const reopenUnit = (id: number, reason: string) => call(api.POST("/api/v1/units/{unit_id}/reopen", { ...unitPath(id), body: { reason } }));
export const reassignUnit = (id: number, userId: number, reason: string) => call(api.POST("/api/v1/units/{unit_id}/reassign", { ...unitPath(id), body: { user_id: userId, reason } }));

export function formatDate(value: string | null | undefined) {
  return value ? new Date(value).toLocaleDateString(undefined, { dateStyle: "medium" }) : "";
}
