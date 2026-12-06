import { useId } from "react";
import styles from "./TextField.module.css";

export interface SelectOption {
  value: string;
  label: string;
}

export interface SelectFieldProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: SelectOption[];
  description?: string;
  /** Shown as the first, empty choice when nothing is chosen yet. */
  placeholder?: string;
  isRequired?: boolean;
  name?: string;
}

/** A labelled native select: the platform control is keyboard and screen-reader
 * accessible everywhere (SC 1.3.1, 4.1.2). */
export function SelectField({ label, value, onChange, options, description, placeholder, isRequired, name }: SelectFieldProps) {
  const id = useId();
  return (
    <div className={styles.field}>
      <label className={styles.label} htmlFor={id}>
        {label}
      </label>
      {description && (
        <span id={`${id}-d`} className={styles.description}>
          {description}
        </span>
      )}
      <select
        id={id}
        name={name}
        className={styles.input}
        value={value}
        required={isRequired}
        aria-describedby={description ? `${id}-d` : undefined}
        onChange={(e) => onChange(e.target.value)}
      >
        {placeholder !== undefined && <option value="">{placeholder}</option>}
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </div>
  );
}
