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
  "/account/totp": {
    title: "Two-step verification",
    body: [
      "Administrator accounts prove a code from an authenticator app at each local sign-in.",
      "If you lose your authenticator, another Administrator can reset it; you then set it up again.",
    ],
  },
  "/admin/users": {
    title: "Users and roles",
    body: [
      "Create accounts here; there is no self-registration. New accounts get a one-time password, shown once, which the user must change.",
      "Open a user to change details, roles, linked identities and sign-in controls. Every change is recorded in the audit log.",
    ],
  },
  "/admin/terms": {
    title: "Terms, sessions and periods",
    body: [
      "Terms are ordered by their sequence number, never by dates or codes. A sequence can change only while the term is planned.",
      "A session belongs to one term and uses its sequence. Periods list their terms and sessions explicitly.",
    ],
  },
  "/admin/organization": {
    title: "Colleges, departments and programs",
    body: [
      "Departments sit under a college; each program has one owning unit and a level.",
      "Renaming or discontinuing a program is recorded; finalized reports keep the name and state they were finalized with.",
    ],
  },
  "/admin/frameworks": {
    title: "Frameworks",
    body: ["Record an agency, its framework and each framework version with its outcomes and effective period."],
  },
  "/admin/settings": {
    title: "Settings",
    body: [
      "Each change takes effect from the term you choose and is recorded with the value it replaces.",
      "Finalized results keep the values they were finalized with. Thresholds change only flags, never official attainment.",
    ],
  },
  "/admin/audit": {
    title: "Audit log",
    body: ["Search by date, user, action or entity. Expand an event to see its previous and new values; free text shows only as changed."],
  },
};

export const DEFAULT_HELP = {
  title: "Help",
  body: ["Help for this page is not written yet. The full guides will be linked here."],
};
