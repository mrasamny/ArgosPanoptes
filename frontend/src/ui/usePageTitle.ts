import { useEffect } from "react";

export const APP_TITLE = "Argos Program Assessment";

/** "Page — Argos Program Assessment": each tab names its page first (D-108; SC 2.4.2). */
export function usePageTitle(page: string) {
  useEffect(() => {
    document.title = `${page} — ${APP_TITLE}`;
  }, [page]);
}
