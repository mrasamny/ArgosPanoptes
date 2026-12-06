import styles from "./reports.module.css";

/** Bar charts for reports (UI design §11.6; AC-29.3). Single-series, horizontal bars in one
 * hue; every value is also written as text beside its bar, each bar has a hover title, and
 * every chart is followed by its data table, so nothing depends on colour or on the chart.
 * The caption states the period, methodology, N and what the chart means. */

export interface Bar {
  label: string;
  value: number;
  text: string;
  marker?: { value: number; label: string };
}

export function BarChart({ caption, bars, max, unit }: { caption: string; bars: Bar[]; max: number; unit: string }) {
  return (
    <figure className={styles.chart}>
      <figcaption>{caption}</figcaption>
      <div className={styles.bars} aria-hidden="true">
        {bars.map((b) => (
          <div key={b.label} className={styles.barRow} title={`${b.label}: ${b.text}`}>
            <span className={styles.barLabel}>{b.label}</span>
            <span className={styles.barTrack}>
              <span className={styles.bar} style={{ width: `${max > 0 ? Math.max(0, Math.min(100, (b.value / max) * 100)) : 0}%` }} />
              {b.marker && <span className={styles.marker} style={{ left: `${(b.marker.value / max) * 100}%` }} title={b.marker.label} />}
            </span>
            <span className={styles.barValue}>{b.text}</span>
          </div>
        ))}
      </div>
      <p className="visually-hidden">The same values are in the table that follows.</p>
      <p className={styles.axis} aria-hidden="true">
        Scale: 0 – {max} {unit}
      </p>
    </figure>
  );
}
