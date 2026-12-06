import type { Term } from "../admin/data";
import { SelectField } from "../ui";

/** "In effect for" selector: terms and sessions in sequence order (BR-R06). */
export function TermPicker({ label = "In effect for", terms, value, onChange }: { label?: string; terms: Term[]; value: number | null; onChange: (id: number) => void }) {
  return (
    <SelectField
      label={label}
      value={value === null ? "" : String(value)}
      onChange={(v) => onChange(Number(v))}
      placeholder={value === null ? "Choose a term" : undefined}
      options={terms.map((t) => ({ value: String(t.id), label: `${t.parent_term_id ? "↳ " : ""}${t.name} (${t.code})` }))}
    />
  );
}
