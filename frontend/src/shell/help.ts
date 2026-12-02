/** Contextual help shown in the help panel, by route (UI design §4.1; SC 3.2.6). The full
 * guides arrive in I-12 (AC-35.4). */
export const HELP: Record<string, { title: string; body: string[] }> = {
  "/": {
    title: "Home",
    body: [
      "Home lists the tasks waiting for you and a summary of your areas.",
      "Use the header to move between areas. Only the areas you have permission for are shown.",
    ],
  },
  "/account/password": {
    title: "Changing your password",
    body: [
      "Use at least 12 characters. A long phrase is easiest to remember; there are no rules about symbols or digits.",
      "Passwords found in lists of common or breached passwords are refused.",
      "Changing your password signs you out everywhere else.",
    ],
  },
};

export const DEFAULT_HELP = {
  title: "Help",
  body: ["Help for this page is not written yet. The full guides will be linked here."],
};
