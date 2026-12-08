import type { ReactNode } from "react";
import { tableStyles } from "../ui";
import { BarChart } from "./charts";
import { REASON, STATUS_TEXT, type Basis, type ResultCard } from "./data";
import styles from "./reports.module.css";

const num = (s: string | null | undefined) => (s ? Number.parseFloat(s) : 0);

/** One outcome result (UI design §11.2), the same at every level. Official or preliminary is
 * stated in text (AC-29.1); targets are compared in words, not colour alone; the diagnostic
 * is labelled and never more prominent than official attainment (AC-24.3); indicators are
 * listed under their own label. */
export function ResultCardView({
  heading,
  card,
  basis,
  period,
  extra,
  exclusions,
  findings,
  children,
}: {
  heading: ReactNode;
  card: ResultCard;
  basis: Basis;
  period: string;
  extra?: ReactNode;
  exclusions?: Record<string, number>;
  /** The "Findings" button (UI design §12), kept apart from the indicators (AC-32.3). */
  findings?: ReactNode;
  children?: ReactNode;
}) {
  const t = card.targets;
  const label = basis === "official" ? "Official" : "Preliminary";
  const meta = `${period} · methodology ${card.configuration.methodology_version} · ${card.n ?? "—"} observations`;
  return (
    <article className={styles.card}>
      <header className={styles.cardHeader}>
        <h3>{heading}</h3>
        <span className={basis === "official" ? styles.official : styles.preliminary}>
          {label.toUpperCase()} · {period}
        </span>
      </header>
      {card.attainment_display === null ? (
        <p className={styles.state}>{card.suppressed ?? STATUS_TEXT[card.status] ?? card.status}</p>
      ) : (
        <>
          <p className={styles.headline}>
            {label} attainment <strong>{card.attainment_display} of 5</strong>
            {card.small_population && <span className={styles.badge}>Small population</span>}
          </p>
          {t && (
            <ul className={styles.facts}>
              <li>
                Mean target {t.mean_target}: {t.mean_met ? "✓ met" : "✗ below target"}
              </li>
              <li>
                {t.at_or_above_share} of observations ≥ {t.observation_threshold}; percentage target {t.percentage_target}%: {t.percentage_met ? "✓ met" : "✗ below target"}
              </li>
            </ul>
          )}
          <p>
            {card.n} observations · {card.datasets} datasets
            {extra}
            {card.low_n && " · few observations: interpret with care"}
          </p>
          {card.status === "incomplete_coverage" && <p className={styles.state}>Incomplete coverage: not every mapped or expected CLO has evidence.</p>}
        </>
      )}
      {card.coverage && (
        <p>
          Coverage: {card.coverage.assessed} of {card.coverage.mapped} mapped CLOs assessed
          {card.coverage.expected !== null && card.coverage.expected !== undefined && ` · ${card.coverage.expected_assessed} of ${card.coverage.expected} expected`}
        </p>
      )}
      {card.diagnostic?.suppressed && <p className={styles.diagnostic}>Diagnostic (equal-weighted CLOs): {card.diagnostic.suppressed}</p>}
      {card.diagnostic && card.diagnostic.value_display && (
        <p className={styles.diagnostic}>
          Diagnostic (equal-weighted CLOs): {card.diagnostic.value_display} · difference {card.diagnostic.difference_display}
          {card.diagnostic.flagged ? ` · ⚑ difference ≥ ${card.diagnostic.difference_threshold}` : ""}
        </p>
      )}
      <Indicators card={card} />
      {exclusions && Object.keys(exclusions).length > 0 && (
        <p>Excluded: {Object.entries(exclusions).map(([r, n]) => `${n} ${REASON[r] ?? r}`).join(", ")}</p>
      )}
      {card.attainment_display !== null && <Details card={card} meta={meta} label={label} />}
      {children}
      {findings && card.attainment_display !== null && <div className={styles.findings}>{findings}</div>}
    </article>
  );
}

function Indicators({ card }: { card: ResultCard }) {
  const c = card.contribution;
  if (!c) return null;
  const items: string[] = [];
  for (const i of c.instruments) {
    if (i.warning) items.push(`Instrument share ≥ ${c.instrument_threshold}% (${i.name}, ${i.share})`);
    if (i.group_graded) items.push(`Group-graded: ${i.name} counts one observation per student as recorded`);
  }
  if (c.instrument_warning_unattributed) items.push(`An instrument contributes ≥ ${c.instrument_threshold}% of observations`);
  for (const line of c.course_lines ?? []) if (line.group_graded) items.push(`${line.course}: includes group-graded evidence`);
  for (const co of c.courses) if (co.warning && co.share) items.push(`Course share ≥ ${c.course_threshold}% (${co.course}, ${co.share})`);
  if (items.length === 0) return null;
  return (
    <div>
      <p className={styles.subhead}>Indicators (rule-based, not findings)</p>
      <ul>
        {items.map((i) => (
          <li key={i}>⚑ {i}</li>
        ))}
      </ul>
    </div>
  );
}

function Details({ card, meta, label }: { card: ResultCard; meta: string; label: string }) {
  const c = card.contribution;
  const t = card.targets;
  const d = card.diagnostic;
  return (
    <div className={styles.details}>
      <details>
        <summary>Distribution</summary>
        <BarChart
          caption={`Pooled distribution of normalized scores (0 – 5). ${meta}. Each bar is the number of observations at that value; the mean is computed from the exact data, not from bars.`}
          bars={card.distribution.map((v) => ({ label: v.value, value: v.count, text: `${v.count}` }))}
          max={Math.max(1, ...card.distribution.map((v) => v.count))}
          unit="observations"
        />
        <Table caption={`Distribution: ${meta}`} head={["Score", "Observations"]} rows={card.distribution.map((v) => [v.value, String(v.count)])} />
        {card.statistics && (
          <p>
            Median {card.statistics.median} · quartiles {card.statistics.q1} – {card.statistics.q3} · standard deviation {card.statistics.sd} · range {card.statistics.minimum} – {card.statistics.maximum}
          </p>
        )}
        {card.categories.length > 0 && (
          <Table caption="Performance categories" head={["Category", "Observations", "Share"]} rows={card.categories.map((x) => [x.label, String(x.count), x.share])} />
        )}
      </details>
      {t && (
        <details>
          <summary>Actual versus target</summary>
          <BarChart
            caption={`${label} attainment against the mean target, and the share of observations at or above ${t.observation_threshold} against the percentage target. ${meta}.`}
            bars={[
              { label: "Attainment (of 5)", value: num(card.attainment_display), text: `${card.attainment_display} (target ${t.mean_target})`, marker: { value: num(t.mean_target), label: `Target ${t.mean_target}` } },
              {
                label: `% ≥ ${t.observation_threshold} (scaled to 5)`,
                value: num(t.at_or_above_share) / 20,
                text: `${t.at_or_above_share} (target ${t.percentage_target}%)`,
                marker: { value: num(t.percentage_target) / 20, label: `Target ${t.percentage_target}%` },
              },
            ]}
            max={5}
            unit="(percentages scaled: 100% = 5)"
          />
          <Table
            caption={`Actual versus target: ${meta}`}
            head={["Measure", "Value", "Target", "Met"]}
            rows={[
              ["Mean attainment", card.attainment_display ?? "", t.mean_target, t.mean_met ? "Yes" : "No"],
              [`Observations ≥ ${t.observation_threshold}`, t.at_or_above_share, `${t.percentage_target}%`, t.percentage_met ? "Yes" : "No"],
            ]}
          />
        </details>
      )}
      {d && d.value_display && (
        <details>
          <summary>Official versus diagnostic</summary>
          <BarChart
            caption={`${label} attainment and the diagnostic (the unweighted mean of each assessed CLO's course-level result). ${meta}. The diagnostic never replaces official attainment.`}
            bars={[
              { label: `${label} attainment`, value: num(card.attainment_display), text: card.attainment_display ?? "" },
              { label: "Diagnostic", value: num(d.value_display), text: d.value_display },
            ]}
            max={5}
            unit="of 5"
          />
          <Table
            caption={`Official versus diagnostic: ${meta}`}
            head={["CLO", "Observations", "Course-level result", "Low N"]}
            rows={d.clos.map((x) => [x.clo, x.n === null ? (x.suppressed ?? "Suppressed") : String(x.n), x.attainment_display ?? "Not assessed", x.low_n ? `Yes (< ${d.low_n_threshold})` : "No"])}
          />
          <p>
            Difference {d.difference_display}; flagged at ≥ {d.difference_threshold}: {d.flagged ? "flagged" : "not flagged"}.
          </p>
        </details>
      )}
      {c && (
        <details>
          <summary>Contributions</summary>
          <BarChart
            caption={`Each instrument's and course's share of the outcome's ${card.n} distinct observations (shares sum to 100%). ${meta}.`}
            bars={[
              ...c.instruments.map((i) => ({ label: `${i.name} (${i.unit})`, value: num(i.share), text: i.share ?? "" })),
              ...(c.course_lines ?? []).map((l) => ({ label: l.summary, value: num(l.share), text: l.share ?? "Suppressed" })),
            ]}
            max={100}
            unit="%"
          />
          <Table
            caption={`Contributions by instrument (warning at ≥ ${c.instrument_threshold}%, institution setting)`}
            head={["Instrument", "Mode", "Mapped items", "Observations", "Share"]}
            rows={[
              ...c.instruments.map((i) => [
                `${i.name} (${i.unit})${i.group_graded ? ", group-graded" : ""}`,
                i.selection_mode === "items" ? "Items" : "Total",
                i.selection_mode === "items" ? String(i.components) : "—",
                String(i.n),
                `${i.share ?? ""}${i.warning ? " ⚑" : ""}`,
              ]),
              ...(c.course_lines ?? []).map((l) => [l.summary, "—", "—", l.n === null ? "Suppressed" : String(l.n), l.share ?? "—"]),
            ]}
          />
          <Table
            caption={`Contributions by course (warning at ≥ ${c.course_threshold}%, institution setting)`}
            head={["Course", "Observations", "Share"]}
            rows={c.courses.map((x) => [x.course, x.suppressed ? x.suppressed : String(x.n), x.suppressed ? "—" : `${x.share ?? ""}${x.warning ? " ⚑" : ""}`])}
          />
          <p>Contributing CLOs (listed, not shares: one dataset can reach several CLOs): {c.clos.join(", ") || "none"}</p>
          <p>Dichotomous share (observations from datasets scored only 0 or 5): {c.dichotomous_share ?? "—"}</p>
        </details>
      )}
      <details>
        <summary>How this was calculated</summary>
        <p>
          {label === "Official" ? "Only finalized sections are included" : "Preliminary: includes evidence not yet finalized"}, with direct evidence only and the mappings in effect for the term. Each observation counts once, even when it reaches
          this outcome through several mappings. Attainment is the total of the normalized scores divided by the number of observations. Targets: mean {card.configuration.mean_target}, threshold {card.configuration.observation_threshold}, percentage {card.configuration.percentage_target}%. Methodology{" "}
          {card.configuration.methodology_version}.
        </p>
      </details>
    </div>
  );
}

export function Table({ caption, head, rows }: { caption: string; head: string[]; rows: string[][] }) {
  return (
    <div className={tableStyles.wrap}>
      <table className={tableStyles.table}>
        <caption>{caption}</caption>
        <thead>
          <tr>
            {head.map((h) => (
              <th key={h} scope="col">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={`${r[0]}-${i}`}>
              {r.map((cell, j) =>
                j === 0 ? (
                  <th key={j} scope="row">
                    {cell}
                  </th>
                ) : (
                  <td key={j}>{cell}</td>
                ),
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
