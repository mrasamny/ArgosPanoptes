import { useState } from "react";
import adminStyles from "../admin/admin.module.css";
import { Alert, Button, CheckboxField, SelectField, TextField } from "../ui";
import { parseDecimal } from "./decimal";
import styles from "./assessments.module.css";
import { addScore, INSTRUMENT_TYPES, REASONS, TYPES_BY_LEVEL, type ComponentType, type DraftInstrument, type InstrumentType, type Level, type Reason } from "./evidence";

interface Row {
  score: string;
  count: string;
}

interface ComponentForm {
  id: number;
  title: string;
  level: Level;
  type: ComponentType;
  max: string;
  min: string;
  mode: "frequencies" | "individual";
  rows: Row[];
  individual: string;
  exclusions: Record<Reason, string>;
}

let nextId = 1;
const emptyExclusions = (): Record<Reason, string> => ({ excused: "", missing: "", ungraded: "", no_score: "", non_numeric: "" });
const newComponent = (): ComponentForm => ({
  id: nextId++,
  title: "",
  level: "total",
  type: "score",
  max: "",
  min: "",
  mode: "frequencies",
  rows: [{ score: "", count: "" }],
  individual: "",
  exclusions: emptyExclusions(),
});

/** Enter scores by hand (UI design §6.4; AC-14.6): per component, individual anonymous
 * scores or a score-frequency table. It produces the same working model as the
 * standardized file, so both routes store identical evidence (AC-13.10). */
export function ManualEntry({ onReady, onCancel }: { onReady: (instruments: DraftInstrument[]) => void; onCancel: () => void }) {
  const [name, setName] = useState("");
  const [type, setType] = useState<InstrumentType>("exam");
  const [date, setDate] = useState("");
  const [direct, setDirect] = useState(true);
  const [grouped, setGrouped] = useState(false);
  const [components, setComponents] = useState<ComponentForm[]>([newComponent()]);
  const [errors, setErrors] = useState<string[]>([]);

  const update = (id: number, change: Partial<ComponentForm>) => setComponents((all) => all.map((c) => (c.id === id ? { ...c, ...change } : c)));

  function next() {
    const problems: string[] = [];
    const title = name.trim().replace(/\s+/g, " ");
    if (!title) problems.push("Give the instrument a name.");
    if (date && !/^\d{4}-\d{2}-\d{2}$/.test(date)) problems.push("Write the date as YYYY-MM-DD.");
    const seen = new Set<string>();
    const built = components.map((c, index) => {
      const label = c.title.trim().replace(/\s+/g, " ") || `Component ${index + 1}`;
      if (!c.title.trim()) problems.push(`Component ${index + 1} needs a name.`);
      if (seen.has(label.toLowerCase())) problems.push(`Two components are named ${label}.`);
      seen.add(label.toLowerCase());
      const max = parseDecimal(c.max);
      const min = parseDecimal(c.min || "0");
      if (max === null || max <= 0n) problems.push(`${label}: the maximum must be a number above 0.`);
      else if (min === null || min < 0n || min >= max) problems.push(`${label}: the minimum must be 0 or more and below the maximum.`);
      const scores = new Map<string, number>();
      if (c.mode === "individual") {
        for (const token of c.individual.split(/[\s,;]+/).filter(Boolean)) {
          if (parseDecimal(token) === null) {
            problems.push(`${label}: each score must be a number (such as 7 or 7.5).`);
            break;
          }
          addScore(scores, token);
        }
      } else {
        c.rows.forEach((r, i) => {
          if (!r.score.trim() && !r.count.trim()) return;
          const count = Number(r.count);
          if (parseDecimal(r.score) === null) problems.push(`${label}, row ${i + 1}: the score must be a number.`);
          else if (!/^\d{1,6}$/.test(r.count.trim()) || count < 1) problems.push(`${label}, row ${i + 1}: the count must be a whole number of at least 1.`);
          else addScore(scores, r.score, count);
        });
      }
      const exclusions = new Map<Reason, number>();
      for (const reason of REASONS) {
        const text = c.exclusions[reason.value].trim();
        if (!text) continue;
        if (!/^\d{1,6}$/.test(text)) problems.push(`${label}: ${reason.label.toLowerCase()} must be a whole number.`);
        else if (Number(text) > 0) exclusions.set(reason.value, Number(text));
      }
      return { key: label, title: label, level: c.level, componentType: c.type, max: c.max.trim(), min: c.min.trim() || "0", scores, exclusions };
    });
    setErrors(problems);
    if (problems.length) return;
    onReady([{ key: title, name: title, instrumentType: type, assessmentDate: date || null, evidenceType: direct ? "direct" : "indirect", groupGraded: grouped, components: built }]);
  }

  return (
    <section className={adminStyles.form} aria-labelledby="manual-heading">
      <h3 id="manual-heading">Enter scores by hand</h3>
      <p className={styles.note}>Enter anonymous scores only: no student names, IDs or emails. Names of instruments and components must not contain statistics.</p>
      {errors.length > 0 && (
        <Alert tone="error" title="Check the entry">
          <ul>
            {errors.map((e) => (
              <li key={e}>{e}</li>
            ))}
          </ul>
        </Alert>
      )}
      <div className={adminStyles.inline}>
        <TextField label="Instrument" value={name} onChange={setName} isRequired />
        <SelectField label="Type" value={type} onChange={(v) => setType(v as InstrumentType)} options={INSTRUMENT_TYPES} />
        <TextField label="Date (optional)" value={date} onChange={setDate} description="YYYY-MM-DD" />
      </div>
      <CheckboxField label="Direct evidence" description="Only direct evidence counts toward attainment." checked={direct} onChange={setDirect} />
      <CheckboxField label="Group-graded" description="Each student's score is the group's, as recorded." checked={grouped} onChange={setGrouped} />
      {components.map((c, index) => (
        <fieldset key={c.id} className={styles.component}>
          <legend>Component {index + 1}</legend>
          <div className={adminStyles.inline}>
            <TextField label="Name" value={c.title} onChange={(v) => update(c.id, { title: v })} isRequired />
            <SelectField
              label="Level"
              value={c.level}
              onChange={(v) => update(c.id, { level: v as Level, type: TYPES_BY_LEVEL[v as Level][0]?.value ?? "score" })}
              options={[
                { value: "total", label: "Total (the whole instrument)" },
                { value: "item", label: "Item (a question or criterion)" },
              ]}
            />
            <SelectField label="Kind" value={c.type} onChange={(v) => update(c.id, { type: v as ComponentType })} options={TYPES_BY_LEVEL[c.level]} />
          </div>
          <div className={adminStyles.inline}>
            <TextField label="Maximum" value={c.max} onChange={(v) => update(c.id, { max: v })} inputMode="decimal" isRequired />
            <TextField label="Minimum (rubrics only)" value={c.min} onChange={(v) => update(c.id, { min: v })} inputMode="decimal" description="The lowest rubric level, if above 0" />
            <SelectField
              label="Entry"
              value={c.mode}
              onChange={(v) => update(c.id, { mode: v as ComponentForm["mode"] })}
              options={[
                { value: "frequencies", label: "Score frequencies" },
                { value: "individual", label: "Individual scores" },
              ]}
            />
          </div>
          {c.mode === "individual" ? (
            <label className={styles.area}>
              <span>Scores, separated by spaces, commas or new lines</span>
              <textarea value={c.individual} onChange={(e) => update(c.id, { individual: e.target.value })} rows={4} />
            </label>
          ) : (
            <div role="group" aria-label={`Score frequencies for component ${index + 1}`}>
              {c.rows.map((r, i) => (
                <div key={i} className={adminStyles.inline}>
                  <TextField label={`Score ${i + 1}`} value={r.score} inputMode="decimal" onChange={(v) => update(c.id, { rows: c.rows.map((x, j) => (j === i ? { ...x, score: v } : x)) })} />
                  <TextField label={`Count ${i + 1}`} value={r.count} inputMode="numeric" onChange={(v) => update(c.id, { rows: c.rows.map((x, j) => (j === i ? { ...x, count: v } : x)) })} />
                </div>
              ))}
              <Button variant="secondary" onPress={() => update(c.id, { rows: [...c.rows, { score: "", count: "" }] })}>
                Add a score row
              </Button>
            </div>
          )}
          <details className={styles.exclusions}>
            <summary>Observations not scored (optional)</summary>
            <div className={adminStyles.inline}>
              {REASONS.map((r) => (
                <TextField key={r.value} label={r.label} value={c.exclusions[r.value]} inputMode="numeric" onChange={(v) => update(c.id, { exclusions: { ...c.exclusions, [r.value]: v } })} />
              ))}
            </div>
          </details>
          {components.length > 1 && (
            <Button variant="quiet" onPress={() => setComponents((all) => all.filter((x) => x.id !== c.id))}>
              Remove component {index + 1}
            </Button>
          )}
        </fieldset>
      ))}
      <div className={styles.actions}>
        <Button variant="secondary" onPress={() => setComponents((all) => [...all, newComponent()])}>
          Add a component
        </Button>
        <Button onPress={next}>Continue</Button>
        <Button variant="quiet" onPress={onCancel}>
          Cancel
        </Button>
      </div>
    </section>
  );
}
