import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { call, type Schemas } from "../admin/data";

export type Unit = Schemas["UnitDetail"];
export type MyUnit = Schemas["MyUnit"];
export type UnitEvidence = Schemas["UnitEvidence"];
export type PreviewResult = Schemas["Preview"];
export type UnitMappings = Schemas["UnitMappings"];
export type MappedInstrument = Schemas["MappedInstrument"];
export type ChecklistItem = Schemas["ChecklistItem"];
export type SectionPreview = Schemas["SectionPreview"];
export type CloResult = Schemas["CloResult"];
export type CopyResult = Schemas["CopyResult"];

export const AKEYS = {
  all: ["assessments"] as const,
  mine: ["assessments", "mine"] as const,
  unit: (id: number) => ["assessments", "unit", id] as const,
  evidence: (id: number) => ["assessments", "evidence", id] as const,
  mappings: (id: number) => ["assessments", "mappings", id] as const,
  checklist: (id: number) => ["assessments", "checklist", id] as const,
  preview: (id: number) => ["assessments", "preview", id] as const,
  sources: (id: number) => ["assessments", "sources", id] as const,
};

export function useMyUnits() {
  return useQuery({ queryKey: AKEYS.mine, queryFn: () => call(api.GET("/api/v1/assessments")) });
}

export function useUnit(id: number) {
  return useQuery({ queryKey: AKEYS.unit(id), queryFn: () => call(api.GET("/api/v1/units/{unit_id}", { params: { path: { unit_id: id } } })) });
}

export function useUnitEvidence(id: number) {
  return useQuery({ queryKey: AKEYS.evidence(id), queryFn: () => call(api.GET("/api/v1/units/{unit_id}/evidence", { params: { path: { unit_id: id } } })) });
}

/** Evidence can change while the assessment is a draft (UI design §6.2). */
export const EDITABLE = new Set(["not_started", "in_progress", "returned"]);

export const FORMAT: Record<string, string> = { manual: "Entered by hand", standard_csv: "Standardized file" };

const unitPath = (id: number) => ({ params: { path: { unit_id: id } } });

export function useMappings(id: number) {
  return useQuery({ queryKey: AKEYS.mappings(id), queryFn: () => call(api.GET("/api/v1/units/{unit_id}/mappings", unitPath(id))) });
}

export function useChecklist(id: number) {
  return useQuery({ queryKey: AKEYS.checklist(id), queryFn: () => call(api.GET("/api/v1/units/{unit_id}/checklist", unitPath(id))) });
}

export function useSectionPreview(id: number, enabled: boolean) {
  return useQuery({ queryKey: AKEYS.preview(id), enabled, queryFn: () => call(api.GET("/api/v1/units/{unit_id}/preview", unitPath(id))) });
}

export function useCopySources(id: number, enabled: boolean) {
  return useQuery({ queryKey: AKEYS.sources(id), enabled, queryFn: () => call(api.GET("/api/v1/units/{unit_id}/mappings/sources", unitPath(id))) });
}

export const MODE_LABEL: Record<string, string> = { total: "Total score", items: "Individual questions or criteria" };

export const STATUS_TEXT: Record<string, string> = {
  calculated: "Calculated",
  incomplete_coverage: "Incomplete coverage",
  insufficient_evidence: "Insufficient evidence: no valid scores",
  not_assessed: "Not assessed: no evidence mapped",
};
