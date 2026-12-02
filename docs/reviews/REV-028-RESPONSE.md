# Development Response to REV-028 — I-0 Foundations Review

| Field | Value |
|---|---|
| Responds to | `docs/reviews/REV-028-I-O.md` (2026-12-02; the report's own ID is I0-REV-001). This response uses the file name, REV-028. |
| Response date | 2026-12-02 |
| Author | Claude Code (development agent) |
| Reviewed revision | `impl/i-0-foundations` at `4122bba` |
| Revised work | `impl/i-0-foundations`: backend session response, frontend sign-out and session renewal, trigger behaviour tests; `I-0-REPORT.md` §11; `TRACEABILITY_MATRIX.md` §5.1; `PROJECT_STATUS.md` |
| Original review report | Not modified |

## 1. Summary

**All three findings are accepted.** Each describes a real defect or gap, confirmed by reading the code before changing it. None needs an owner decision: the corrections restore approved behaviour (SRS AC-02.8, UI design §15.3, database design §15) and change no approved design.

While correcting I0-002, I found and fixed two related defects in my own code. They are listed in §3.

| Finding | Classification | Correction | Owner approval |
|---|---|---|---|
| I0-001 Failed sign-out is presented as successful (High) | Accepted | Sign-out succeeds in the browser only after the server confirms it; otherwise the user stays signed in and is told so | No |
| I0-002 Failed session renewal can leave a stale signed-in screen (Medium) | Accepted | The server reports its idle deadline; the browser shows that deadline, which moves only when a renewal succeeds | No |
| I0-003 Trigger behaviour is not verified across the baseline schema (Medium) | Accepted | One behaviour test for every one of the 50 triggers, including every exception path the design allows | No |

## 2. Finding-by-Finding Response

### I0-001 — Failed sign-out is presented as successful (High)

**Classification: Accepted.**

**Rationale.** The finding is correct. `useSignOut` awaited the request but ignored the response. A 403 (for example, a missing CSRF token), a 500 or a network failure all led to "You have signed out." while the server session and its cookie stayed valid. A user on a shared computer could walk away believing they had signed out. High is the right severity.

**Correction.**

- `frontend/src/shell/session.ts`: `useSignOut()` now returns whether sign-out completed.
  - **204** (session ended) or **401** (the server has no session for this cookie): the CSRF token is forgotten and the user goes to the sign-in page with "You have signed out."
  - **Any other status, or no response:** nothing is cleared, and it returns `false`.

  Counting 401 as signed out is a judgement: 401 means the server holds no session for this browser, so nothing is left to end.
- `frontend/src/shell/Layout.tsx`: on failure, an error alert (`role="alert"`) says: "Sign-out did not complete, so your session may still be active. Try again. If it keeps failing, close every browser window." The CSRF token is kept, so a retry can succeed.
- The server was already correct; a new test confirms it.

**Verification.**

| Test | What it shows |
|---|---|
| `App.test.tsx`: "stays signed in and says so when the server refuses it / fails / cannot be reached" (403, 500, network error) | No success message; the alert appears; the home page stays; a retry sends the CSRF token |
| `App.test.tsx`: "treats a session the server no longer has as signed out" | A 401 leads to the signed-out page |
| `tests/api/test_auth.py`: `test_rejected_sign_out_leaves_the_session_and_successful_one_ends_it` | A refused logout leaves the session valid; a confirmed one clears the cookie, and the session then returns 401 |
| Mutation check | Removing the status check makes the 403 and 500 cases fail |

### I0-002 — Failed session renewal can leave a stale signed-in screen (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct, and the defect went further than described.

1. **The extension was assumed before the request.** `SessionTimeout` moved its local deadline forward before `fetchSession()` returned, in both the automatic renewal and "Stay signed in", and request errors were not caught. During a network failure, continued activity kept pushing the screen's deadline forward while the server session expired.
2. **The deadline could be wrong even when every request succeeded.** The server records activity at most once a minute (`identity/sessions.py`). A request within a minute of the last recorded activity does not extend the server's deadline, yet the browser treated every successful request as an extension.

**Correction.** The browser no longer predicts the deadline; it shows the one the server enforces.

- **Server:** the session response gains `idle_expires_at`, the time the server will end the session unless it is used again. It is computed by the same code that enforces the limit (`ActiveSession.idle_expiry_at`; at sign-in and password change, creation time plus the idle limit), capped at the absolute limit. The OpenAPI document and the generated client types are regenerated.
- **Browser (`SessionTimeout.tsx`):**
  - The deadline is read from the session. It changes only when a renewal succeeds and stores a new session.
  - Renewal attempts are limited to one a minute, with no overlapping requests.
  - A failed renewal leaves the deadline unchanged. In the "Still there?" dialog, the error "Argos could not be reached, so your session has not been extended. Try again." appears, and the countdown keeps running.
  - A 401 sends the user to the sign-in page with "You were signed out."
- **Sign-in page:** arriving with an ended session now clears the cached session, as it already did after a sign-out. Without this, a stale cached session could send the user straight back to the shell.

This adds one field to an I-0 API response and changes no approved behaviour. UI design §15.3 is unchanged, so this is recorded as a clarification in the increment report (plan §11.3), not as a PD- item.

**Verification.**

| Test | What it shows |
|---|---|
| `App.test.tsx`: "'Stay signed in' does not extend the session when the server cannot be reached / fails" | The error appears in the dialog; the countdown is not extended |
| `App.test.tsx`: "'Stay signed in' signs out when the server has already ended the session" | A 401 reaches the sign-in page with the session-ended message |
| `App.test.tsx`: "with continued activity, when renewals succeed / fail the warning appears" | Eight minutes of activity against a 10-minute session: with failing renewals the warning appears on time; with successful ones it does not |
| `tests/api/test_auth.py`: `test_session_reports_the_server_idle_deadline` | The deadline is in UTC with an explicit offset, about 30 minutes ahead, within the absolute limit; it stays the same within a minute of the last activity and moves after |

### I0-003 — Trigger behaviour is not verified across the baseline schema (Medium)

**Classification: Accepted.**

**Rationale.** The finding is correct. Database design §15 requires that "each trigger refuses its forbidden update and delete; the purge passes while its guard row is present". `test_schema.py` checked that every trigger exists, but checked behaviour only for selected tables. Untested behaviour included:

- deletes from `instrument`, `component`, `exclusion_count` and `program_report_snapshot`;
- updates to `evidence_dataset`, `exclusion_count` and most version tables;
- the update paths of the `org_unit` and `term` placement triggers;
- several allowed paths, such as editing descriptive columns, a guarded delete of every evidence table, and a cycle that is not finalized.

**Correction.** New file `backend/tests/db/test_triggers.py`. It runs as the app account, against the schema the real migrations build, in a transaction that is rolled back.

- **One case per trigger, driven by the trigger list.** `test_trigger_behaviour` runs once for each of the 50 triggers in `triggers_0001.TRIGGERS`. A trigger without a case fails the test, so a trigger added later cannot go untested.
- **A row in every protected table.** `seed.protected()` adds a row to each of the 24 tables that carry an update or delete trigger; `test_every_protected_table_has_a_seeded_row` checks this.
- **Every column, one at a time.** Each column a trigger protects is changed individually and must be refused with that trigger's message: for refuse-all tables, every stored column. The test sets the column to NULL, or to a value of its type if it is already NULL. MySQL runs BEFORE triggers ahead of NOT NULL, CHECK and foreign-key checks, so the refusal the test sees is the trigger's own.
- **Every allowed exception, exercised:**

| Exception | Checked |
|---|---|
| Descriptive columns stay editable | The non-protected columns of each version table must equal the design §5 list exactly (`clo_version`: `code`, `description`; `plo_version`: also `title`; `instrument_version`: `name`, `instrument_type`, `assessment_date`, `max_score`; none elsewhere), and each must update successfully |
| Purge-guarded deletes | Each of the seven purge-only tables refuses a delete without the guard and allows one with it (children first, as a purge deletes) |
| Never deletable, even in a purge | Delete-refused tables still refuse with the guard present |
| `component` | `title` editable; `retired_at` set once (cannot be cleared or changed afterwards); a replacement must name a retired component |
| Finalized `unit_assessment` | Reopen columns set once (cannot be cleared or changed); `status_reason` cleared only by the purge, which clears nothing else; a cycle that is not finalized can be changed and deleted |
| `org_unit`, `term` | Placement enforced on both insert and update; valid placements accepted; `sequence` changes only while `planned` |
| `audit_event` | Refused by privilege for the app account, and by trigger for the migrate account, which holds the privileges |

**Supporting change.** `triggers_0001.py` exposes three lists it already used inline (`IMMUTABLE_COLUMNS`, `COMPONENT_FIXED_COLUMNS`, `FINALIZED_CYCLE_COLUMNS`), so the tests check the same columns the triggers protect. The generated DDL is byte-for-byte identical; the hash of the `TRIGGERS` list was compared before and after.

**Verification.** 51 tests pass. A mutation check confirmed that the tests catch weakened triggers. Three changes were made to the triggers:

- `clo_version.status` dropped from its trigger;
- `component.level` dropped from its trigger;
- `exclusion_count`'s guarded delete replaced with a refusal.

Six cases failed as expected, and the triggers were then restored.

## 3. Related Defects Found and Fixed

1. **Session times were read as local time.** The API sent `absolute_expires_at` as a naive UTC time with no offset, and browsers read a date-time without an offset as local time. In a US time zone the 15-minute warning before the absolute limit would have been hours off. Both times are now sent with `+00:00`, and a test checks this.
2. **The session-ended redirect could bounce back.** After the idle limit, the browser moved to the sign-in page while its cached session was still present, and the page could redirect to the shell. Fixed as described under I0-002.

## 4. Test Results After the Corrections

| Suite | Result |
|---|---|
| Backend pytest (MySQL 8.4, rebuilt from empty) | **133 passed** (80 before, plus 51 trigger tests and 2 session tests) |
| Backend ruff, mypy `--strict`, import-linter | Clean |
| Frontend Vitest | **16 passed** (7 before, plus 9) |
| Frontend ESLint, `tsc`, production build | Clean |
| End-to-end, Chromium with axe-core | **5 passed** |
| OpenAPI and generated types | Regenerated; CI's drift check compares them |

CI run 46930105720 at `9d8a184`: backend, frontend, and end-to-end on Chromium and Firefox all passed.

## 5. Owner Decisions Needed

None.

## 6. Ready for Follow-Up Review

Yes. `impl/i-0-foundations`, at the commit that adds this response.
