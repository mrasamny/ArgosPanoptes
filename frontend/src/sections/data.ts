import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { call, type Schemas } from "../admin/data";

export type Section = Schemas["Section"];
export type Group = Schemas["Group"];
export type ProgressItem = Schemas["ProgressItem"];

export const SKEYS = {
  all: ["sections"] as const,
  list: (term: number) => ["sections", "list", term] as const,
  groups: (term: number) => ["sections", "groups", term] as const,
  progress: (term: number) => ["sections", "progress", term] as const,
  one: (id: number) => ["sections", "one", id] as const,
  versions: (id: number) => ["sections", "versions", id] as const,
};

export function useSections(term: number | null) {
  return useQuery({
    queryKey: SKEYS.list(term ?? 0),
    enabled: term !== null,
    queryFn: () => call(api.GET("/api/v1/sections", { params: { query: { term: term ?? 0 } } })),
  });
}

/** Assessment statuses in words, with the text shown beside any symbol (SC 1.4.1). */
export const STATUS: Record<string, string> = {
  not_started: "Not started",
  in_progress: "In progress",
  submitted: "Submitted",
  returned: "Returned",
  finalized: "Finalized",
  not_required: "Not required",
};

export function sectionLabel(s: { subject: string; course_number: string; section_number: string }) {
  return `${s.subject} ${s.course_number}-${s.section_number}`;
}
