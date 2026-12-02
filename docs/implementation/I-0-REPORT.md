# Increment Report — I-0 Foundations

| Field | Value |
|---|---|
| Increment | I-0 Foundations (implementation plan v1.0 §3) |
| Branch | `impl/i-0-foundations` (commits `aff5089`, `683f62f`, `7dbd473`, and this report's commit) |
| Date | 2026-12-02 |
| Author | Claude Code (development agent) |
| Status | **Revised after REV-028 and REV-029; ready for follow-up review.** Not merged; merging into `main` needs the owner's approval of this increment (D-113). |

## 1. Work Completed

| Plan item (§3, I-0) | Delivered |
|---|---|
| Repository layout | `backend/`, `frontend/`, `deploy/dev/`, `tools/` as in plan §11.4. `importers/` starts with I-5. |
| CI | `.github/workflows/ci.yml`: backend lint, format, types, import rules, migrations from empty, tests on MySQL 8.4; frontend lint, types, unit tests, build, dependency audit; OpenAPI and generated-type drift checks; end-to-end tests on Chromium and Firefox. Random per-run passwords; no secrets. Results in §4. |
| Compose development stack | `deploy/dev/compose.yaml`: MySQL 8.4 with the database design §12.2 settings (binary, general and slow logs off; strict SQL mode; UTC; `local_infile` off) and the three accounts of §12.1. `make dev-env` writes random development passwords into an ignored `.env`. |
| Flask skeleton with module boundaries and import-linter rules | `argos` package with all 17 modules of architecture §5.1 (most empty until their increment). Three import-linter contracts: the engine imports nothing from the application or frameworks; only `api` imports Flask; the module layers of §5.1. |
| React shell | Sign-in, password change (forced when required), header showing only permitted areas, skip link, breadcrumb, help panel in a fixed place, user menu, page titles "*Page* — Argos Program Assessment" (D-108), idle warning two minutes ahead and the absolute-limit banner (UI design §15.3). |
| OpenAPI generation and the generated client | flask-smorest generates OpenAPI 3.1, published only to signed-in users. `make openapi` regenerates `frontend/src/api/openapi.json` and its TypeScript types; the client is `openapi-fetch`. |
| Alembic `0001` and `0002` | `0001`: all 59 tables, keys, constraints and 50 triggers of database design v1.0, plus table-level grants (the app account has SELECT and INSERT only on `audit_event`). `0002`: methodology M-1.0 and the seven institutional settings. Forward-only. |
| Local sign-in, sessions, CSRF | Argon2id; 12-character minimum with no composition rules; an offline common and breached password list; throttling and temporary lockout under HMAC keys with one failure message; server-side sessions storing only token hashes; 30-minute idle and 12-hour absolute limits; every session ends on password change; a CSRF header on every state change. |
| Authorization decision function, deny by default, CI check | `access.policy.authorize()`; an operation without a declared action stops the application at startup and fails a test; an unknown action is denied. Scope is resolved at access time. |
| Audit writer | `audit.service.write()`: refuses floating-point values, copied free text, and reasons on events about a reporting unit. |
| Revision clock | `db.revision.versioning()` (ADR-013), with a test that concurrent transactions commit in revision order. |
| Design tokens and the `ui` starter set | Contrast-checked tokens; `Button`, `TextField`, `Alert`, `Modal`, `usePageTitle`, all built on React Aria Components (ADR-014). |
| Synthetic data generator skeleton | `tools/synthgen`: seeded and deterministic; frequency tables only, with no student-level data; includes sections under 5 students for withholding cases. |
| Break-glass tool (database design §13) | `argos-break-glass`: prompts for the password, creates the one break-glass Administrator, audited. |

## 2. Files

- `backend/`: `pyproject.toml`, `alembic.ini`, `migrations/` (`schema_0001.py`, `triggers_0001.py`, `versions/0001_baseline.py`, `versions/0002_reference_data.py`), `schema/column_catalogue.csv`, `src/argos/` (`api`, `access`, `identity`, `audit`, `db`, `ops`, `sections`, and empty packages for the other modules), `tests/` (`db/`, `api/`, `test_synthgen.py`).
- `frontend/`: Vite, TypeScript and ESLint configuration; `src/api`, `src/shell`, `src/ui`, `src/styles`; `e2e/`.
- `deploy/dev/`: Compose file, MySQL configuration, account initialization, `.env.example`.
- `tools/`: `synthgen/`, `build_password_list.py`, `e2e_user.py`.
- `.github/workflows/ci.yml`, `Makefile`, `.editorconfig`, `.gitignore` (one line added).
- Documentation: this report; `docs/requirements/TRACEABILITY_MATRIX.md` §5; `docs/PROJECT_STATUS.md`.

## 3. Requirements Addressed (plan §10.2, I-0 row)

| Criterion | Result |
|---|---|
| AC-02.1, AC-02.2, AC-02.3 | Pass (automated) |
| AC-02.8 (local) | Pass. Deactivation is tested now; method disablement arrives with its controls in I-2. |
| AC-03.4 | Pass for every I-0 operation. The same checks cover every later operation. |
| AC-34.2 | Pass: database privileges and triggers |
| Database design §15: schema, trigger, privilege and revision-clock tests | Pass. The purge transaction itself is I-10; its guard and failure path are tested now. |
| *Part:* AC-03.1 | The decision part passes, tested with fixtures (§10.2b). It completes at I-5. |
| *Part:* AC-34.1 | Audit records exist for every I-0 action (§10.1, item 8). |

The test for each criterion is listed in `TRACEABILITY_MATRIX.md` §5.1. Supporting tests for AC-03.5 and AC-04.3 (both I-2 criteria) already exist.

## 4. Tests and Results

| Suite | Result |
|---|---|
| Backend: pytest against MySQL 8.4, with the test database rebuilt from empty by the real migrations each run | **80 passed** |
| Backend: ruff (lint and format), mypy `--strict`, import-linter (3 contracts) | All clean |
| Frontend: Vitest component tests | **7 passed** |
| Frontend: ESLint, `tsc`, production build | Clean. The build emits no inline script, so a strict CSP can apply. |
| End-to-end: Playwright on Chromium, with axe-core (WCAG 2.2 AA tags) and a keyboard-only sign-in | **5 passed** |
| End-to-end: Playwright on Firefox | Runs in CI only: Firefox cannot start in this machine's sandbox ("Could not find profile folder"). |
| CI, first run (`ecd08a9`) | Backend and frontend jobs passed. End-to-end: 8 passed, 2 failed. Both failures were Firefox tabs crashing inside the axe-core scan ("Page crashed"), not failed assertions. Fix: axe runs on Chromium only, because it checks the DOM and ARIA tree, which do not depend on the browser; Firefox keeps every functional check; CI uses one Playwright worker. The result of the re-run is in §10. |
| `npm audit` | 0 vulnerabilities |

## 5. Decisions and Clarifications (plan §11.3)

None of these changes approved behaviour. They are recorded for review.

1. **The migrate account holds GRANT OPTION.** Database design §12.1 lists DDL privileges only. MySQL cannot remove one table from a database-wide grant, so each migration grants the app account its privileges table by table, which needs GRANT OPTION. This is how `audit_event` gets SELECT and INSERT only.
2. **The CSRF token is an HMAC of the session id**, under the application secret. The database still stores only its hash, as designed. The page can therefore get the same token back after a reload without the token being stored anywhere.
3. **Sign-in is the only public write.** It accepts JSON only, so a cross-site form cannot submit it. It has no CSRF token because no session exists yet.
4. **Administrator rights fail closed until I-2.** No session satisfies MFA until TOTP and the OIDC claim check exist (AC-02.4, AC-02.12), so the policy grants no Administrator right yet. The break-glass account can sign in but has no Administrator powers until it enrols TOTP.
5. **A session that must change its password can only change it** (the AC-02.6 groundwork); every other action is denied.
6. **The section position lookup** (for AC-03.1) joins curriculum and organization tables in one read-only query in the `sections` module. Callers pass the result to `authorize()`, so the `access` module depends only on its own data.
7. **The development API runs on port 5050.** Port 5000 is taken by macOS AirPlay.
8. **TypeScript is pinned to 5.9.3.** The ESLint and OpenAPI tools do not yet support TypeScript 7.
9. **The common-password list** (SecLists, MIT) is stored as sorted SHA-256 prefixes of its 738,270 entries of 12 or more characters, so the repository holds no plaintext list. It is checked locally only.
10. **`finding` scope CHECK.** Each level requires its own scope column, a direct reading of "the scope columns required by `finding_level`". I-9 may tighten it.

## 6. Assumptions

- IA-02 holds: Docker runs on the owner's laptop (confirmed by this increment).
- GitHub Actions is available on the repository (IA-01). See §8.

## 7. Known Limitations

- **CSP for the single-page app (I-10).** React Aria inserts one small `<style>` element at runtime (for `touch-action`). The API's own CSP is unaffected. The nginx CSP for the SPA, written in I-10, must either allow that one style by hash or accept that the style is blocked, which affects touch panning only. Decide in I-10.
- **Firefox end-to-end tests run only in CI** (§4), and the automated accessibility scan runs on Chromium only. Manual Firefox and Safari accessibility checks remain part of the pre-release review (UI design §15.2).
- `importers/` is created in I-5. The synthetic generator has no database loader yet; loaders arrive with the services they need.
- During I-0, while adding entries to the repository's `.gitignore`, I overwrote the file with a shorter one. I noticed before committing and restored the original exactly. The committed change adds one line.

## 8. Outstanding Questions and Actions for the Owner

- **CI runs on GitHub Actions.** The first push's run was cancelled when a newer push replaced it; later pushes ran normally. Nothing is needed from the owner.
- No new Q- or PD- items.

## 9. Recommended Next Steps

1. **Codex:** review I-0.
2. **Owner:** approve I-0 and its merge into `main`.
3. **Development agent:** I-1, the calculation engine (no database dependency; it can start once I-0 is approved).

## 10. CI Result After the Fix

| Run | Commit | Backend | Frontend | End-to-end (Chromium and Firefox) |
|---|---|---|---|---|
| 46892145869 | `6dc1b5e` | Passed | Passed | Passed |

Every I-0 check passes in CI (definition of done, §10.1, item 2).

## 11. Revision After REV-028

All three findings were accepted (`docs/reviews/REV-028-RESPONSE.md`).

| Finding | Correction |
|---|---|
| I0-001 (High) Failed sign-out shown as successful | The browser treats sign-out as complete only on 204 or 401; otherwise the user stays signed in and an error alert says so |
| I0-002 (Medium) Failed renewal leaves a stale screen | The session response gains `idle_expires_at`, the server's own deadline. The browser shows it and moves it only after a successful renewal; failures are reported in the "Still there?" dialog |
| I0-003 (Medium) Trigger behaviour not verified everywhere | `tests/db/test_triggers.py`: one case for each of the 50 triggers, driven by the trigger list; every protected column checked separately; every allowed exception exercised |

**Clarification (plan §11.3).** `idle_expires_at` is a new field in the session response. Behaviour in UI design §15.3 is unchanged.

**Related fixes.**

- Session times are now sent in UTC with an explicit offset; browsers had been reading them as local time.
- The sign-in page now clears a stale cached session after an ended session, as it already did after a sign-out.

**Tests.**

- Backend: 133 passed.
- Frontend: 16 component tests passed.
- End-to-end on Chromium: 5 passed.
- Lint, type and import checks: clean.

**CI.** Run 46930105720 at `9d8a184`: backend, frontend, and end-to-end on Chromium and Firefox all passed.

## 12. Revision After REV-029

| Finding | Correction |
|---|---|
| I0-004 (Medium) Version primary keys remain editable | `id` is protected by the immutability trigger of all ten version tables that have one. Tests check that every primary-key column of each version table is protected, and that a key change on an unreferenced row is refused by the trigger itself (`docs/reviews/REV-029-RESPONSE.md`) |

**Clarifications (plan §11.3).**

- Database design §6.2 allows updates only to descriptive columns, and `id` is not one, so this brings the code into line with the approved design.
- Baseline migration `0001` is amended rather than followed by a corrective `0003`, because it has not reached `main` and no database has been deployed.
- A local development database migrated earlier needs `make db-reset`.

**Tests.**

- Backend: 154 passed.
- Lint, type and import checks: clean.
