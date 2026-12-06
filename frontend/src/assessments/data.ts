import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { call, type Schemas } from "../admin/data";

export type Unit = Schemas["UnitDetail"];
export type MyUnit = Schemas["MyUnit"];
export type UnitEvidence = Schemas["UnitEvidence"];
export type PreviewResult = Schemas["Preview"];

export const AKEYS = {
  all: ["assessments"] as const,
  mine: ["assessments", "mine"] as const,
  unit: (id: number) => ["assessments", "unit", id] as const,
  evidence: (id: number) => ["assessments", "evidence", id] as const,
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
