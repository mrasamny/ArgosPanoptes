# I-0 independent review

## 1. Review metadata

- Review ID: I0-REV-001
- Date: 2026-12-02
- Phase: I-0 Foundations
- Reviewed commit: 4122bbaaf19dca05e27027fbc61f2c870d2663d8 on impl/i-0-foundations, relative to main
- Scope: The I-0 implementation, migrations, CI and tests, assessed against the approved SRS, architecture, database and UI designs, implementation plan, decisions, prior reviews, and I-0 development report.

## 2. Executive summary

I-0 delivers the planned foundations and has substantial security and database test coverage. Two browser session failures need correction, and the database test suite does not yet meet the approved trigger verification requirement. I recommend revision before approval.

## 3. Summary of findings

| Critical | High | Medium | Low | Advisory |
|---:|---:|---:|---:|---:|
| 0 | 1 | 2 | 0 | 0 |

## 4. Detailed findings

### I0-001 — Failed sign-out is presented as successful — High

Category: Security and session handling. Basis: SRS AC-02.8; approved UI design’s sign-out action.

useSignOut ignores the logout response, clears the client’s CSRF token, and navigates to the sign-in page. SignInPage then clears the cached session and displays “You have signed out.” This also happens when the server returns an error, such as 403. The server session and cookie can remain valid, so reopening the application can restore access.

Correction: Show sign-out success only after the server confirms session termination. Handle failed requests explicitly. Verify: Simulate a rejected logout, confirm the UI does not claim success, and confirm a successful logout invalidates the server session.

### I0-002 — Failed session renewal can leave a stale signed-in screen — Medium

Category: Reliability and session handling. Basis: SRS AC-02.8; UI design §15.3.

SessionTimeout advances its local idle timer before fetchSession() succeeds. Both the automatic renewal and “Stay signed in” paths leave request failures unhandled. With continued activity during a network failure, the browser can keep renewing its local timer while the server session expires, leaving the screen appearing signed in.

Correction: Update the local deadline after confirmed renewal, and handle request failures without claiming an extension. Verify: Simulate network failure and a server-expired session during both renewal paths; the UI must not show an unconfirmed extension.

### I0-003 — Trigger behavior is not verified across the baseline schema — Medium

Category: Database test coverage. Basis: Database design §15 and implementation plan §3.

The schema tests confirm that declared triggers exist, but behavioral update and delete tests cover selected tables rather than every protected table in the trigger definitions. Trigger presence alone does not establish that each forbidden change is refused, as the approved verification list requires.

Correction: Add representative forbidden update and delete checks for every protected table, including each distinct exception path. Verify: The migrated MySQL schema rejects those statements through the application account.

## 5. Validation performed

I inspected the branch diff and commit, approved documents and decisions, implementation report, authentication and authorization code, session handling, migrations, and relevant backend, frontend, and end-to-end tests. The reported CI run passed at 6dc1b5e; the only subsequent change through the reviewed commit is the development report. I did not execute tests or change repository files. No assessment calculation engine is delivered in I-0, so numerical assessment examples were outside this review.

## 6. Outstanding questions

None requiring a new project owner policy decision.

## 7. Overall recommendation

Recommend revision and follow-up review. This is advisory; approval remains with the project owner.