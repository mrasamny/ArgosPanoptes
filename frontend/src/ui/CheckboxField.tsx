import { useId } from "react";
import styles from "./CheckboxField.module.css";

export interface CheckboxFieldProps {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  description?: string;
  isDisabled?: boolean;
}

/** A labelled native checkbox with an optional description of its effect (SC 3.3.2). */
export function CheckboxField({ label, checked, onChange, description, isDisabled }: CheckboxFieldProps) {
  const id = useId();
  return (
    <div className={styles.field}>
      <input
        id={id}
        type="checkbox"
        className={styles.box}
        checked={checked}
        disabled={isDisabled}
        aria-describedby={description ? `${id}-d` : undefined}
        onChange={(e) => onChange(e.target.checked)}
      />
      <div>
        <label htmlFor={id} className={styles.label}>
          {label}
        </label>
        {description && (
          <p id={`${id}-d`} className={styles.description}>
            {description}
          </p>
        )}
      </div>
    </div>
  );
}
