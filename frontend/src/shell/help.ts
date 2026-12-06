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
  "/curriculum": {
    title: "Curriculum",
    body: [
      "Open a program for its PLOs, targets, performance categories and expected evidence, and its CLO→PLO map.",
      "Courses and their CLOs are shared: one course, included in several programs' curricula. Only the course's owning unit changes its CLOs.",
    ],
  },
  "/curriculum/courses": {
    title: "Courses and CLOs",
    body: [
      "A course without a responsible program is pending assignment; only an Administrator assigns one, from the programs whose curriculum includes it.",
      "Bulk import reads your CSV in the browser. Each row creates the course and its curricula together, or nothing.",
    ],
  },
  "/curriculum/confirmations": {
    title: "Mappings needing confirmation",
    body: [
      "When a CLO is revised, every program that maps it, except the course's responsible program, must confirm its mapping; until then the mapping does not count from the revision's term.",
      "Compare the old and new text, then confirm the mapping or end it.",
    ],
  },
  "/assessments": {
    title: "Assessments",
    body: [
      "Your sections and section groups for each term, with their status. Open one to add its evidence.",
    ],
  },
  "/assessments/:id": {
    title: "Your section's assessment",
    body: [
      "Four steps, in any order: 1 add evidence, 2 map it to CLOs, 3 review the preliminary results, 4 check and submit.",
      "Files are read on this computer. Only anonymous counts of scores are sent; names, IDs and the file itself never leave your browser.",
      "Use the standardized template, or enter scores by hand. Then enter the number of eligible students: enrolled at grading, excluding withdrawn students and the Test Student.",
      "With fewer than 5 eligible students, or no count, no scores are kept: the instruments are recorded as withheld.",
      "Saving the same evidence again changes nothing. Changed scores replace the saved ones, or are added as a separate administration if the assessment was given twice.",
      "Mapping: tick the CLOs each instrument measures. Map either its total score or its individual questions, never both. Mapping questions counts more observations, so it gives the instrument more weight. Changes are saved as you make them.",
      "Other sections of the same course this term: \"Copy mappings\" shows what will be copied, and what has no match, before anything changes.",
    ],
  },
  "/reports": {
    title: "Reports",
    body: [
      "Choose a term (and whether to include its sessions), then a program, a course or a section. PLO and CLO filters narrow the results shown.",
      "Official results include finalized sections only. Preliminary results include evidence not yet finalized and are labelled on every card.",
      "Counts are observations (scores), not students. Attainment is the total of normalized scores divided by observations, so each observation counts once.",
      "What you see depends on your access: outside your own courses, results are shown per course only, and small groups (fewer than 5 observations) are suppressed.",
    ],
  },
  "/sections": {
    title: "Sections",
    body: [
      "Choose a term, then add sections one at a time or import them from a CSV file read in this browser. Section numbers are kept as typed, so \"01\" stays \"01\".",
      "Open a section to assign instructors. You can search existing accounts or create an instructor account; its one-time password is shown once, and the account can reach only its assigned sections.",
      "Progress lists required sections by status. Marking a section's assessment not required removes it from monitoring.",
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
