import { Button as AriaButton, type ButtonProps as AriaButtonProps } from "react-aria-components";
import styles from "./Button.module.css";

export interface ButtonProps extends AriaButtonProps {
  variant?: "primary" | "secondary" | "quiet";
}

/** Accessible button (React Aria): keyboard, press and focus behaviour handled for us. */
export function Button({ variant = "primary", className, ...props }: ButtonProps) {
  const classes = [styles.button, styles[variant], typeof className === "string" ? className : ""]
    .filter(Boolean)
    .join(" ");
  return <AriaButton {...props} className={classes} />;
}
