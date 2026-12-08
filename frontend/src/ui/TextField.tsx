import {
  FieldError,
  Input,
  Label,
  Text,
  TextArea,
  TextField as AriaTextField,
  type TextFieldProps as AriaTextFieldProps,
} from "react-aria-components";
import styles from "./TextField.module.css";

export interface TextFieldProps extends Omit<AriaTextFieldProps, "children"> {
  label: string;
  description?: string;
  errorMessage?: string;
  /** Several lines of text (a finding, a comment). */
  multiline?: boolean;
}

/** Labelled text input with description and inline error (SC 1.3.1, 3.3.1). Paste and
 * password managers are never blocked (SC 3.3.8). */
export function TextField({ label, description, errorMessage, multiline, ...props }: TextFieldProps) {
  return (
    <AriaTextField {...props} className={styles.field} isInvalid={Boolean(errorMessage) || props.isInvalid}>
      <Label className={styles.label}>{label}</Label>
      {description && (
        <Text slot="description" className={styles.description}>
          {description}
        </Text>
      )}
      {multiline ? <TextArea className={styles.input} rows={5} /> : <Input className={styles.input} />}
      <FieldError className={styles.error}>{errorMessage}</FieldError>
    </AriaTextField>
  );
}
