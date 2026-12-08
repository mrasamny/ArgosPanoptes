import type { ReactNode } from "react";
import { useSearchParams } from "react-router";
import { problemText, useTerms } from "../admin/data";
import { Breadcrumb } from "../shell/Layout";
import { Alert, CheckboxField, SelectField, usePageTitle } from "../ui";
import { FindingsButton } from "../findings/FindingsPanel";
import type { FindingScope } from "../findings/data";
import { ExportButton } from "./ExportDialog";
import { Finalized } from "./Finalized";
import { ResultCardView, Table } from "./ResultCardView";
import { useCourseReport, useProgramReport, useReportScope, useSectionReport, type Basis, type CourseReport, type ProgramReport, type Scope, type SectionReport } from "./data";
import styles from "./reports.module.css";

/** Reports (UI design §11): one filter bar (AC-29.2) — term with or without its sessions,
 * program, course, section, PLO and CLO — and the section, course or program report it
 * selects. Every model arrives already filtered for the viewer (BR-R09); this page renders
 * only what it receives. The filters are kept in the address. */
export function ReportsPage() {
  usePageTitle("Reports");
  const [params, setParams] = useSearchParams();
  const terms = useTerms();
  const topTerms = (terms.data ?? []).filter((t) => !t.parent_term_id);
  const termId = params.get("term") ? Number(params.get("term")) : null;
  const scopeQuery = useReportScope(termId);
  const scope: Scope = {
    term: termId ?? 0,
    sessions: params.get("sessions") === "true",
    basis: params.get("basis") === "preliminary" ? "preliminary" : "official",
  };
  const program = params.get("program") ? Number(params.get("program")) : null;
  const course = params.get("course") ? Number(params.get("course")) : null;
  const unit = params.get("section") ? Number(params.get("section")) : null;
  const outcome = params.get("outcome") ?? "";
  // Built from the latest parameters, so quick successive changes never undo each other.
  const set = (key: string, value: string, clear: string[] = []) =>
    setParams(
      (prev) => {
        const next = new URLSearchParams(prev);
        if (value) next.set(key, value);
        else next.delete(key);
        for (const k of clear) next.delete(k);
        return next;
      },
      { replace: true },
    );
  const options = scopeQuery.data;
  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Reports" }]} />
      <h1>Reports</h1>
      <section className={styles.filters} aria-label="Report filters">
        <SelectField
          label="Term"
          value={termId ? String(termId) : ""}
          placeholder="Choose a term"
          onChange={(v) => set("term", v, ["program", "course", "section", "outcome"])}
          options={topTerms.map((t) => ({ value: String(t.id), label: t.name }))}
        />
        <CheckboxField label="Include its sessions" checked={scope.sessions} onChange={(c) => set("sessions", c ? "true" : "")} />
        <fieldset className={styles.basis}>
          <legend>Results</legend>
          {(["official", "preliminary"] as Basis[]).map((b) => (
            <label key={b}>
              <input type="radio" name="basis" checked={scope.basis === b} onChange={() => set("basis", b === "official" ? "" : b)} />
              {b === "official" ? "Official (finalized sections only)" : "Preliminary (includes evidence not yet finalized)"}
            </label>
          ))}
        </fieldset>
        {options && (
          <>
            {options.programs.length > 0 && (
              <SelectField
                label="Program"
                value={program ? String(program) : ""}
                placeholder="All my programs"
                onChange={(v) => set("program", v, ["course", "section", "outcome"])}
                options={options.programs.map((p) => ({ value: String(p.id), label: p.label }))}
              />
            )}
            {options.courses.length > 0 && (
              <SelectField
                label="Course"
                value={course ? String(course) : ""}
                placeholder="Any course"
                onChange={(v) => set("course", v, ["section", "outcome"])}
                options={options.courses.map((c) => ({ value: String(c.id), label: c.label }))}
              />
            )}
            {options.units.length > 0 && (
              <SelectField
                label="Section"
                value={unit ? String(unit) : ""}
                placeholder="Any section"
                onChange={(v) => set("section", v, ["outcome"])}
                options={options.units.map((u) => ({ value: String(u.id), label: u.label }))}
              />
            )}
          </>
        )}
      </section>
      {terms.isError && <Alert tone="error" title={problemText(terms.error)} />}
      {scopeQuery.isError && <Alert tone="error" title={problemText(scopeQuery.error)} />}
      {!termId && <p>Choose a term to see reports.</p>}
      {termId && !program && !course && !unit && options && <p>Choose a program, a course or a section.</p>}
      {termId && unit !== null && <SectionView id={unit} basis={scope.basis} outcome={outcome} onOutcome={(v) => set("outcome", v)} />}
      {termId && unit === null && course !== null && <CourseView id={course} scope={scope} outcome={outcome} onOutcome={(v) => set("outcome", v)} />}
      {termId && unit === null && course === null && program !== null && <ProgramView id={program} scope={scope} outcome={outcome} onOutcome={(v) => set("outcome", v)} />}
    </>
  );
}

function OutcomeFilter({ label, value, onChange, items }: { label: string; value: string; onChange: (v: string) => void; items: { id: number; code: string }[] }) {
  return <SelectField label={label} value={value} placeholder="All" onChange={onChange} options={items.map((i) => ({ value: String(i.id), label: i.code }))} />;
}

function Header({ title, basis, period, methodology }: { title: string; basis: Basis; period: string; methodology: string }) {
  return (
    <>
      <h2>
        {title} · {period} · <span className={basis === "official" ? styles.official : styles.preliminary}>{basis === "official" ? "OFFICIAL" : "PRELIMINARY"}</span>
      </h2>
      <p className={styles.note}>Methodology {methodology}. Counts are observations (scores), not students.</p>
      {basis === "preliminary" && <Alert tone="info" title="Preliminary: includes evidence not yet finalized. These results are not official." />}
    </>
  );
}

function Limitations({ text }: { text: string }) {
  return (
    <section aria-labelledby="limitations" className={styles.block}>
      <h2 id="limitations">Statistical limitations</h2>
      <p>{text}</p>
    </section>
  );
}

/** What a new finding on this report is linked to, in words (AC-32.2). */
function linkedTo(s: FindingScope, label: string) {
  if (s.kind === "snapshot") return "this finalized report";
  const basis = s.kind === "course" ? s.scope.basis : s.kind === "program" || s.kind === "unit" ? s.basis : "official";
  return `the ${basis} results for ${label} as they are now`;
}

function period(r: { term: string; sessions: boolean }) {
  return `${r.term}${r.sessions ? " (incl. sessions)" : ""}`;
}

// --- Program report (UI design §11.4) --------------------------------------------------------

function ProgramView({ id, scope, outcome, onOutcome }: { id: number; scope: Scope; outcome: string; onOutcome: (v: string) => void }) {
  const q = useProgramReport(id, scope);
  if (q.isError) return <Alert tone="error" title={problemText(q.error)} />;
  if (!q.data) return <p role="status">Loading…</p>;
  return (
    <>
      <ProgramBody r={q.data} outcome={outcome} onOutcome={onOutcome} findings={{ kind: "program", program: id, term: scope.term, basis: scope.basis }} />
      <Finalized program={id} term={scope.term} />
    </>
  );
}

/** A program report's content: the live report, or a finalized snapshot (I-8). */
export function ProgramBody({
  r,
  outcome,
  onOutcome,
  title,
  findings,
  actions,
}: {
  r: ProgramReport;
  outcome: string;
  onOutcome: (v: string) => void;
  title?: string;
  findings: FindingScope;
  actions?: ReactNode;
}) {
  const shown = r.plos.filter((p) => !outcome || String(p.plo_id) === outcome);
  const meets = r.plos.filter((p) => p.card.targets?.mean_met).length;
  const below = r.plos.filter((p) => p.card.targets && !p.card.targets.mean_met).length;
  const unassessed = r.plos.filter((p) => p.card.attainment_display === null).length;
  return (
    <section aria-label="Program report">
      <Header title={title ?? `Program report · ${r.program} ${r.program_name}`} basis={r.basis as Basis} period={period(r)} methodology={r.methodology_version} />
      <p>
        Summary: {r.plos.length} PLOs · {meets} meet the mean target · {below} below · {unassessed} without a result
      </p>
      <div className={styles.actions}>
        {actions ?? (findings.kind === "program" && <ExportButton program={r.program_id} term={r.term_id} programLabel={`${r.program} ${r.program_name}`} />)}
        <FindingsButton scope={findings} target={{ level: "program" }} title={`Program · ${r.program}`} linkedTo={linkedTo(findings, period(r))} />
      </div>
      <OutcomeFilter label="PLO" value={outcome} onChange={onOutcome} items={r.plos.map((p) => ({ id: p.plo_id, code: p.code }))} />
      {shown.map((p) => (
        <ResultCardView
          key={p.plo_id}
          heading={
            <>
              {p.code} {p.title}
              {p.outcome_codes.length > 0 && <span className={styles.note}> · framework outcomes {p.outcome_codes.join(", ")}</span>}
            </>
          }
          card={p.card}
          basis={r.basis as Basis}
          period={period(r)}
          findings={<FindingsButton scope={findings} target={{ level: "plo", plo: p.plo_id }} title={`${p.code} · ${r.program}`} linkedTo={linkedTo(findings, period(r))} />}
          extra={
            <>
              {` · ${p.sections} ${p.sections === 1 ? "section" : "sections"}`}
              {p.withheld_sections > 0 && ` · ${p.withheld_sections} ${p.withheld_sections === 1 ? "section" : "sections"} withheld (fewer than 5 students)`}
            </>
          }
        >
          <details>
            <summary>Trace</summary>
            <ul className={styles.trace}>
              {p.trace.map((t) => (
                <li key={t.clo_id}>
                  {t.code} of {t.course} ({t.attainment_display ? `course result ${t.attainment_display}, ${t.n} obs` : (t.suppressed ?? "no result")})
                  {t.small_population && <span className={styles.badge}>Small population</span>}
                  {t.shared_with.length > 0 && <span className={styles.note}> · shared: also used by {t.shared_with.join(", ")}</span>}
                  {(t.definitions ?? 1) > 1 && <span className={styles.note}> · combines results from {t.definitions} versions of this CLO's definition</span>}
                  {t.restricted && <span className={styles.note}> · section detail not available at your access level</span>}
                  {t.sections.length > 0 && (
                    <ul>
                      {t.sections.map((s) => (
                        <li key={s.unit_id}>
                          {s.label} ({s.attainment_display ?? "—"}, {s.n} obs){s.small_population && <span className={styles.badge}>Small population</span>}
                          <ul>
                            {s.instruments.map((i) => (
                              <li key={i.name}>
                                {i.name} ({i.selection_mode === "items" ? "questions or criteria" : "total"}, {i.n} obs): {i.datasets.map((d) => `${d.component} (${d.n} obs, mean ${d.mean_display ?? "—"})`).join(", ")}
                              </li>
                            ))}
                          </ul>
                        </li>
                      ))}
                    </ul>
                  )}
                </li>
              ))}
            </ul>
          </details>
        </ResultCardView>
      ))}
      <section aria-labelledby="coverage" className={styles.block}>
        <h2 id="coverage">Coverage</h2>
        <Table
          caption="CLOs addressed in the curriculum, and evidence collected this term"
          head={["PLO", "CLO", "Addressed in the curriculum", "Evidence collected", "Expected this term"]}
          rows={r.coverage_map.map((m) => [r.plos.find((p) => p.plo_id === m.plo_id)?.code ?? "", m.clo, m.addressed ? "Yes" : "No", m.evidence_collected ? "Yes" : "No", m.expected ? "Yes" : "—"])}
        />
        <h3>Sections</h3>
        <p className={styles.note}>Withheld sections (fewer than 5 students) are listed separately from sections never imported.</p>
        <Table
          caption="Sections by state"
          head={["Section or course", "Evidence", "Withheld", "Never imported"]}
          rows={[
            ...r.units.map((u) => [u.label, u.state === "evidence" ? "Yes" : "", u.state === "withheld" ? "Yes" : "", u.state === "never_imported" ? "Yes" : ""]),
            ...r.unit_counts.map((c) => [
              `${r.contributing_courses.find((x) => x.course_id === c.course_id)?.course ?? "A course"} (counts only)`,
              String(c.evidence),
              String(c.withheld),
              String(c.never_imported),
            ]),
          ]}
        />
      </section>
      <section aria-labelledby="shared" className={styles.block}>
        <h2 id="shared">Contributing courses and shared-course evidence</h2>
        <ul>
          {r.contributing_courses.map((c) => (
            <li key={c.course_id}>
              {c.course}
              {c.shared_with.length > 0 && ` · shared course: also in ${c.shared_with.join(", ")}`}
            </li>
          ))}
        </ul>
        <p className={styles.note}>{r.caution}</p>
      </section>
      <Limitations text={r.limitations} />
    </section>
  );
}

// --- Course report (UI design §11.3) ---------------------------------------------------------

function CourseView({ id, scope, outcome, onOutcome }: { id: number; scope: Scope; outcome: string; onOutcome: (v: string) => void }) {
  const q = useCourseReport(id, scope);
  if (q.isError) return <Alert tone="error" title={problemText(q.error)} />;
  if (!q.data) return <p role="status">Loading…</p>;
  const r: CourseReport = q.data;
  const shown = r.clos.filter((c) => !outcome || String(c.clo_id) === outcome);
  const fscope: FindingScope = { kind: "course", course: id, scope };
  return (
    <section aria-label="Course report">
      <Header title={`Course report · ${r.course} ${r.title}`} basis={r.basis as Basis} period={period(r)} methodology={r.methodology_version} />
      {r.viewer === "restricted" && <p className={styles.note}>Course-level results only: section detail is not available at your access level.</p>}
      {r.viewer === "instructor" && <p className={styles.note}>Your sections are named; other sections are anonymized and small groups are suppressed.</p>}
      {r.note && <Alert tone="info" title={r.note} />}
      <div className={styles.actions}>
        <FindingsButton scope={fscope} target={{ level: "course" }} title={`${r.course}`} linkedTo={linkedTo(fscope, period(r))} />
      </div>
      <OutcomeFilter label="CLO" value={outcome} onChange={onOutcome} items={r.clos.map((c) => ({ id: c.clo_id, code: c.code }))} />
      {shown.map((c) => (
        <ResultCardView
          key={c.clo_id}
          heading={`${c.code} ${c.description}`}
          card={c.card}
          basis={r.basis as Basis}
          period={period(r)}
          findings={<FindingsButton scope={fscope} target={{ level: "clo", clo: c.clo_id }} title={`${r.course} ${c.code}`} linkedTo={linkedTo(fscope, period(r))} />}
        >
          {c.units.length > 0 && (
            <Table
              caption={`${c.code}: by section (course result pools the sections' observations)`}
              head={["Section", "Attainment", "Observations"]}
              rows={c.units.map((u) => [u.label + (u.small_population ? " (small population)" : ""), u.attainment_display ?? (u.suppressed ?? "—"), u.n === null ? "—" : String(u.n)])}
            />
          )}
        </ResultCardView>
      ))}
      {r.units.length > 0 && (
        <Table
          caption="Each section's instruments and observation counts"
          head={["Section", "Status", "Instruments (observations)"]}
          rows={r.units.map((u) => [u.label, u.status, u.instruments.map((i) => `${i.name} (${i.n})`).join(", ") || "—"])}
        />
      )}
      {r.withheld.length > 0 && <p>Withheld (fewer than 5 students): {r.withheld.map((w) => w.label).join(", ")}</p>}
      <Limitations text={r.limitations} />
    </section>
  );
}

// --- Section report (AC-29.5) ----------------------------------------------------------------

function SectionView({ id, basis, outcome, onOutcome }: { id: number; basis: Basis; outcome: string; onOutcome: (v: string) => void }) {
  const q = useSectionReport(id, basis);
  if (q.isError) return <Alert tone="error" title={problemText(q.error)} />;
  if (!q.data) return <p role="status">Loading…</p>;
  const r: SectionReport = q.data;
  const shown = r.clos.filter((c) => !outcome || String(c.clo_id) === outcome);
  return (
    <section aria-label="Section report">
      <Header title={`Section report · ${r.label}`} basis={r.basis as Basis} period={`status: ${r.status.replace("_", " ")}`} methodology={r.methodology_version} />
      {!r.included && <Alert tone="info" title={basis === "official" ? "This section has not been finalized, so it has no official results." : "This section is not included."} />}
      {r.withheld && <Alert tone="info" title="Evidence for this section was withheld (fewer than 5 students)." />}
      <OutcomeFilter label="CLO" value={outcome} onChange={onOutcome} items={r.clos.map((c) => ({ id: c.clo_id, code: c.code }))} />
      {shown.map((c) => (
        <ResultCardView
          key={c.clo_id}
          heading={`${c.code} ${c.description}`}
          card={c.card}
          basis={r.basis as Basis}
          period={r.label}
          exclusions={c.exclusions}
          findings={
            <FindingsButton
              scope={{ kind: "unit", unit: id, basis }}
              target={{ level: "section_clo", clo: c.clo_id }}
              title={`${r.label} ${c.code}`}
              linkedTo={`the ${basis} results of ${r.label} as they are now`}
            />
          }
        />
      ))}
      <Limitations text={r.limitations} />
    </section>
  );
}
