import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";
import { api } from "../api/client";
import adminStyles from "../admin/admin.module.css";
import { call, problemText, useInvalidate } from "../admin/data";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, Modal, SelectField, tableStyles, usePageTitle } from "../ui";
import styles from "./curriculum.module.css";
import { CKEYS, termOptions, type CurriculumMap } from "./data";
import { TermPicker } from "./TermPicker";
import { useProgramContext } from "./useProgram";

type Toggle = { cloId: number; ploId: number; label: string; plo: string; on: boolean };

/** S-15 CLO→PLO map and curriculum map (UI design §9.3; AC-10.1, AC-10.2, AC-10.5). Cells
 * show what the curriculum addresses at the term; "evidence collected" comes with reports. */
export function MapPage() {
  const ctx = useProgramContext();
  const invalidate = useInvalidate();
  const name = ctx.program ? `${ctx.program.name} (${ctx.program.code})` : "Program";
  usePageTitle(`CLO→PLO map — ${name}`);
  const canManage = ctx.program?.can_manage ?? false;
  const map = useQuery({
    queryKey: CKEYS.map(ctx.programId, ctx.termId ?? 0),
    enabled: ctx.termId !== null,
    queryFn: () => call(api.GET("/api/v1/programs/{program_id}/map", { params: { path: { program_id: ctx.programId }, query: { term: ctx.termId ?? 0 } } })),
  });
  const [toggle, setToggle] = useState<Toggle | null>(null);
  const [term, setTerm] = useState("");
  const [message, setMessage] = useState<{ tone: "success" | "error"; text: string } | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function save() {
    if (!toggle) return;
    setError(null);
    try {
      await call(
        api.POST("/api/v1/programs/{program_id}/clo-mappings", {
          params: { path: { program_id: ctx.programId } },
          body: { clo_id: toggle.cloId, plo_id: toggle.ploId, active: !toggle.on, effective_from_term_id: Number(term) },
        }),
      );
      setMessage({ tone: "success", text: toggle.on ? `${toggle.label} is no longer mapped to ${toggle.plo}.` : `${toggle.label} is now mapped to ${toggle.plo}.` });
      setToggle(null);
      await invalidate(CKEYS.all);
    } catch (err) {
      setError(problemText(err));
    }
  }

  if (ctx.programs.isSuccess && !ctx.program) return <Alert tone="error" title="This program is not in your scope." />;
  const data = map.data;
  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Curriculum", to: "/curriculum" }, { label: name, to: `/curriculum/programs/${ctx.programId}` }, { label: "CLO→PLO map" }]} />
      <h1>CLO→PLO map</h1>
      <p>
        {name}
        {!canManage && " · read only"}
      </p>
      <div className={adminStyles.toolbar}>
        <TermPicker label="Map for" terms={ctx.terms} value={ctx.termId} onChange={ctx.setTermId} />
      </div>
      {message && <Alert tone={message.tone} title={message.text} />}
      {map.isError && <Alert tone="error" title={problemText(map.error)} />}
      {data && (
        <>
          <Matrix
            data={data}
            canManage={canManage}
            onToggle={(t) => {
              setError(null);
              setTerm(String(ctx.termId ?? ""));
              setToggle(t);
            }}
          />
          <GapAnalysis data={data} />
          <Relationships data={data} />
        </>
      )}
      {toggle && (
        <Modal
          title={toggle.on ? `End the mapping of ${toggle.label} to ${toggle.plo}` : `Map ${toggle.label} to ${toggle.plo}`}
          isOpen
          onOpenChange={(open) => !open && setToggle(null)}
          actions={
            <>
              <Button onPress={() => void save()} isDisabled={!term}>
                Save
              </Button>
              <Button variant="secondary" onPress={() => setToggle(null)}>
                Cancel
              </Button>
            </>
          }
        >
          {error && <Alert tone="error" title={error} />}
          <SelectField label="Effective from" value={term} onChange={setTerm} options={termOptions(ctx.terms)} isRequired description="Defaults to the term shown. Results already finalized are not affected." />
        </Modal>
      )}
      <p>
        <Link to="/curriculum/confirmations">Mappings needing confirmation</Link>
      </p>
    </>
  );
}

function cloLabel(data: CurriculumMap, cloId: number) {
  const clo = data.clos.find((c) => c.id === cloId);
  const course = data.courses.find((c) => c.id === clo?.course_id);
  return clo && course ? `${course.subject} ${course.number} ${clo.code}` : String(cloId);
}

function Matrix({ data, canManage, onToggle }: { data: CurriculumMap; canManage: boolean; onToggle: (t: Toggle) => void }) {
  if (data.plos.length === 0 || data.clos.length === 0) {
    return <p>{data.plos.length === 0 ? "No PLO is in effect for this term." : "No CLO of a course in the curriculum is in effect for this term."}</p>;
  }
  const cell = (cloId: number, ploId: number) => data.mappings.find((m) => m.clo_id === cloId && m.plo_id === ploId);
  return (
    <div className={tableStyles.wrap}>
      <table className={`${tableStyles.table} ${styles.matrix}`}>
        <caption>CLOs (rows) addressed by PLOs (columns) for the selected term</caption>
        <thead>
          <tr>
            <th scope="col">CLO</th>
            {data.plos.map((p) => (
              <th key={p.id} scope="col" title={p.title}>
                {p.code}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.clos.map((c) => {
            const course = data.courses.find((x) => x.id === c.course_id);
            const label = cloLabel(data, c.id);
            return (
              <tr key={c.id}>
                <th scope="row">
                  {label}
                  {course?.shared && <span className={styles.flag}>shared, owned by {course.owning_unit_name}</span>}
                </th>
                {data.plos.map((p) => {
                  const m = cell(c.id, p.id);
                  return (
                    <td key={p.id}>
                      <input
                        type="checkbox"
                        checked={Boolean(m)}
                        disabled={!canManage}
                        aria-label={`${label} mapped to ${p.code}`}
                        onChange={() => onToggle({ cloId: c.id, ploId: p.id, label, plo: p.code, on: Boolean(m) })}
                      />
                      {m?.confirmation === "needs_confirmation" && (
                        <span className={styles.flag}>
                          <span aria-hidden="true">⚠ </span>needs confirmation
                        </span>
                      )}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function GapAnalysis({ data }: { data: CurriculumMap }) {
  const plo = (id: number) => data.plos.find((p) => p.id === id)?.code ?? String(id);
  const g = data.gaps;
  const list = (items: string[], empty: string) =>
    items.length ? (
      <ul>
        {items.map((i) => (
          <li key={i}>{i}</li>
        ))}
      </ul>
    ) : (
      <p>{empty}</p>
    );
  return (
    <section className={adminStyles.section} aria-labelledby="gaps-heading">
      <h2 id="gaps-heading">Gap analysis</h2>
      <h3>Unmapped PLOs</h3>
      {list(g.unmapped_plos.map(plo), "Every PLO is mapped.")}
      <h3>Unmapped CLOs</h3>
      {list(g.unmapped_clos.map((c) => cloLabel(data, c)), "Every CLO is mapped.")}
      <h3>PLOs without contributing courses</h3>
      <p className={styles.help}>Mapped, but only through mappings needing confirmation or courses no longer in the curriculum.</p>
      {list(g.plos_without_contributing_courses.map(plo), "None.")}
      <h3>PLOs reached by several mapping paths</h3>
      <p className={styles.help}>Informational: evidence reached by several paths is still counted once.</p>
      {list(
        g.plos_with_several_paths.map((x) => `${plo(x.plo_id)}: ${x.clo_ids.map((c) => cloLabel(data, c)).join(", ")} (${x.course_count} course${x.course_count === 1 ? "" : "s"})`),
        "None.",
      )}
    </section>
  );
}

/** AC-10.5: course–program, course–CLO, CLO–PLO and PLO–framework outcome, as nested lists. */
function Relationships({ data }: { data: CurriculumMap }) {
  return (
    <section className={adminStyles.section} aria-labelledby="rel-heading">
      <h2 id="rel-heading">Relationships for the term</h2>
      <ul className={adminStyles.tree}>
        {data.courses.map((course) => (
          <li key={course.id}>
            <strong>
              {course.subject} {course.number} {course.title}
            </strong>{" "}
            ({course.requirement}
            {course.shared ? `; owned by ${course.owning_unit_name}` : ""})
            <ul>
              {data.clos
                .filter((c) => c.course_id === course.id)
                .map((c) => (
                  <li key={c.id}>
                    {c.code}: {c.description}
                    <ul>
                      {data.mappings
                        .filter((m) => m.clo_id === c.id)
                        .map((m) => {
                          const p = data.plos.find((x) => x.id === m.plo_id);
                          const outcomes = data.outcome_mappings.filter((o) => o.plo_id === m.plo_id).map((o) => `${o.framework_name} ${o.outcome_code}`);
                          return (
                            <li key={m.id}>
                              → {p?.code} {p?.title}
                              {m.confirmation === "needs_confirmation" ? " (needs confirmation)" : ""}
                              {outcomes.length > 0 && ` → ${outcomes.join(", ")}`}
                            </li>
                          );
                        })}
                    </ul>
                  </li>
                ))}
            </ul>
          </li>
        ))}
      </ul>
    </section>
  );
}
