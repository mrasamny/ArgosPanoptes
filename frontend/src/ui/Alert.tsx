import type { ReactNode } from "react";
import styles from "./Alert.module.css";

const ICONS = { error: "!", success: "✓", warning: "!", info: "i" } as const;
const WORDS = { error: "Error", success: "Done", warning: "Warning", info: "Note" } as const;

export interface AlertProps {
  tone: keyof typeof ICONS;
  title?: string;
  children?: ReactNode;
  /** "assertive" interrupts (errors); "polite" waits (status messages, SC 4.1.3). */
  live?: "assertive" | "polite" | "off";
}

/** A message with words and an icon as well as colour (SC 1.4.1). */
export function Alert({ tone, title, children, live = tone === "error" ? "assertive" : "polite" }: AlertProps) {
  return (
    <div
      className={`${styles.alert} ${styles[tone]}`}
      role={live === "assertive" ? "alert" : live === "polite" ? "status" : undefined}
    >
      <span className={styles.icon} aria-hidden="true">
        {ICONS[tone]}
      </span>
      <div>
        <span className="visually-hidden">{WORDS[tone]}: </span>
        {title && <p className={styles.title}>{title}</p>}
        {children && <div className={styles.body}>{children}</div>}
      </div>
    </div>
  );
}
