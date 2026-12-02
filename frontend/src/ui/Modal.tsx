import type { ReactNode } from "react";
import { Dialog, Heading, Modal as AriaModal, ModalOverlay } from "react-aria-components";
import styles from "./Modal.module.css";

export interface ModalProps {
  title: string;
  isOpen: boolean;
  onOpenChange?: (open: boolean) => void;
  isDismissable?: boolean;
  role?: "dialog" | "alertdialog";
  children: ReactNode;
  actions?: ReactNode;
}

/** Modal dialog with focus containment and restoration (React Aria). */
export function Modal({ title, isOpen, onOpenChange, isDismissable = true, role = "dialog", children, actions }: ModalProps) {
  return (
    <ModalOverlay
      className={styles.overlay}
      isOpen={isOpen}
      onOpenChange={onOpenChange}
      isDismissable={isDismissable}
      isKeyboardDismissDisabled={!isDismissable}
    >
      <AriaModal className={styles.modal}>
        <Dialog className={styles.dialog} role={role}>
          <Heading slot="title">{title}</Heading>
          {children}
          {actions && <div className={styles.actions}>{actions}</div>}
        </Dialog>
      </AriaModal>
    </ModalOverlay>
  );
}
