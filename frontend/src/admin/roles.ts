import type { Schemas } from "./data";

const ROLE = { administrator: "Administrator", director: "Director", stakeholder: "Stakeholder" } as const;

/** "Director · manage · Program: BS Computer Science" (UI design §10.2). */
export function roleLabel(r: Schemas["RoleAssignment"]): string {
  const role = ROLE[r.role as keyof typeof ROLE] ?? r.role;
  const scope =
    r.scope_type === "institution"
      ? "Institution"
      : `${r.scope_type === "program" ? "Program" : "Unit"}: ${r.scope_name ?? r.scope_code ?? "?"}`;
  return `${role} · ${r.access} · ${scope}`;
}
