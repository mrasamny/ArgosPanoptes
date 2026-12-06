# Increment Report — I-2 Administration and Structure

| Field | Value |
|---|---|
| Increment | I-2 Administration and structure (implementation plan v1.0 §3) |
| Branch | `impl/i-2-administration` (from `main` at `0540d7a`; commits `2688f5c`, `e2f7973`, `1bdf865` and the REV-031 revision, §11) |
| Date | 2026-12-05 |
| Author | Claude Code (development agent) |
| Status | **Approved by the owner and merged into `main` (D-119)**, after REV-031 (§11). |

## 1. Work Completed

| Plan item (§3, I-2) | Delivered |
|---|---|
| Users and roles | Administrator user management: create (one-time password, shown once), search, edit details, deactivate and reactivate, role assignments over institution, unit or program scope. Screens S-19 (`/admin/users`, `/admin/users/:id`). |
| OIDC sign-in and linking | Authorization code flow with PKCE (S256), `state`, `nonce` and a confidential client; ID token signature, issuer, audience, expiry, issue time and nonce verified. Linking by (issuer, subject); optional verified-email linking to exactly one active user; Administrator link and unlink. Sign-in page offers single sign-on when configured. |
| Administrator TOTP | RFC 6238 codes, secrets encrypted with an application key, replay refused, guessing throttled. A local Administrator session can do nothing but enrol or verify until it proves a code; the session is then replaced by one that satisfies MFA. Screen `/account/totp`. |
| The MFA claim check | An Administrator's OIDC sign-in is accepted only if `amr` contains `mfa` or `acr` is on the allow-list; otherwise refused and audited. The application refuses to start with Authentik's default `acr` on the list. |
| Per-user sign-in controls | Local and OIDC sign-in switches per user, each ending only that method's sessions; password reset; TOTP reset; global local sign-in switch with the break-glass exception. |
| Colleges, departments, programs | Two-level tree; programs with a unique code, level and owning unit; rename, level, code and discontinuation audited. Screen S-21 (`/admin/organization`). |
| Terms, sessions, periods | Terms ordered by sequence; sessions under a term, inheriting its sequence; activate, close, reopen; periods listing terms and sessions explicitly. Screen S-20 (`/admin/terms`). |
| Frameworks and outcomes | Agency, framework, framework version with effective period and outcomes. Screen S-22 (`/admin/frameworks`). |
| Settings | The seven institution-wide targets and thresholds as term-effective versions on the revision clock, each change audited with the value it replaces; k = 5 shown as fixed. Screen S-23 (`/admin/settings`). |
| Audit log screen | Search by date range, user, action and entity, paginated, with previous and new values. Screen S-24 (`/admin/audit`). |

Every endpoint declares its action; the policy has rules for every I-2 action (architecture §7 rows for users, settings, organization, terms, frameworks and the audit log). Editable records carry a `version`; updates need `If-Match` (428 without it, 412 when stale).

## 2. Files

- **Backend, new:** `argos/fieldcrypt.py`, `argos/errors.py`, `db/rows.py`, `identity/totp.py`, `identity/oidc.py`, `identity/admin.py`, `access/assignments.py`, `org/service.py`, `terms/service.py`, `curriculum/frameworks.py`, `settings/service.py`; `api/common.py`, `api/users.py`, `api/org.py`, `api/terms.py`, `api/reference.py`.
- **Backend, changed:** `config.py`, `access/model.py`, `access/policy.py`, `identity/service.py`, `identity/throttle.py`, `audit/service.py` (search), `api/__init__.py`, `api/auth.py` (TOTP, OIDC, methods), `api/security.py`, `api/errors.py`, `api/schemas.py`, `pyproject.toml` (Authlib, pyotp, `argos-encrypt-secret`, the audit layer).
- **Backend tests, new:** `tests/api/test_totp.py`, `test_oidc.py`, `test_users.py`, `test_admin_reference.py`; changed: `tests/api/conftest.py`, `test_authorization.py`, `tests/db/test_schema.py`.
- **Frontend, new:** `src/admin/` (eight screens, data hooks, styles, tests), `src/shell/TotpPage.tsx`, `src/ui/SelectField.tsx`, `CheckboxField.tsx`, `Table.module.css`, `e2e/admin.spec.ts`; changed: `App.tsx`, `shell/Layout.tsx`, `shell/SignInPage.tsx`, `shell/help.ts`, `test/fetch.ts`, `e2e/global-setup.ts`, generated `api/openapi.json` and `api/schema.d.ts`.
- **Other:** `tools/e2e_user.py` (`--admin`), `Makefile` (`dev-env` adds the field key), `deploy/dev/.env.example`.
- **Documentation:** this report; `TRACEABILITY_MATRIX.md` §5.3; `PROJECT_STATUS.md`.
- **No migration.** The approved schema already had every table I-2 uses.

## 3. Requirements Addressed (plan §10.2, I-2 row)

| Criterion | Status at I-2 |
|---|---|
| AC-01.1, AC-01.3 – AC-01.6 | Complete |
| AC-02.4 – AC-02.7, AC-02.9 – AC-02.11 | Complete |
| AC-03.3, AC-03.5 | Complete |
| AC-04.1, AC-04.3, AC-04.4 | Complete |
| AC-05.1, AC-05.3 – AC-05.5 | Complete |
| AC-09.1 | Complete |
| AC-25.5 | Complete: the threshold change is audited (flag at 50%, none at 95%, attainment unchanged) |
| AC-34.3 | Complete |
| *Part:* AC-02.12 | The application's claim check, against a test provider in CI. The provider demonstration on staging is I-12. |
| *Part:* AC-04.2 | Rename and discontinuation keep their audited history. The finalized report is I-8. |
| *Part:* AC-24.4 | Threshold changes are audited (I-1 covers inputs and recorded values). The snapshot is I-8. |
| *Part:* AC-34.1 | Every action I-2 adds is audited, each with a test (§10.1, item 8). |

Also re-verified: AC-02.8 now covers deactivation and method disablement; AC-03.4 covers every I-2 operation. Tests per criterion: `TRACEABILITY_MATRIX.md` §5.3.

## 4. Tests and Results

| Suite | Result |
|---|---|
| Backend: pytest against MySQL 8.4, database rebuilt from empty by the migrations | **337 passed** (266 before I-2; 71 new) |
| Backend: ruff, mypy `--strict`, import-linter (3 contracts) | Clean |
| Frontend: Vitest component tests | **25 passed** (9 new) |
| Frontend: ESLint, `tsc`, production build, `npm audit` | Clean; 0 vulnerabilities |
| End-to-end on Chromium, with axe-core on every I-2 screen | **6 passed** (1 new: an Administrator proves TOTP, then uses each Admin screen) |
| End-to-end on Firefox | Passed in CI (§10) |
| OpenAPI document and generated types | Up to date |
| CI | Passed: run 47586814586 (§10) |

The OIDC tests run the whole flow against a test provider with its own RSA key, discovery and JWKS documents, and a token endpoint that checks PKCE and client authentication. They cover the claim check (amr `pwd`, no claim, Authentik's default `acr`, amr `mfa`, an allow-listed `acr`), linking (verified email, two users, unverified, no match), and refusal of tokens with a wrong key, audience, issuer, expiry, state or PKCE verifier.

## 5. Decisions and Clarifications (plan §11.3)

None of these changes approved behaviour. They are recorded for review.

1. **`audit` is a shared lower layer.** Architecture §5.1 requires each owning service to write its audit record in the same transaction, but its dependency table lists no dependencies for `org` and `terms`, which must audit their changes (AC-05.4, AC-34.1). Database design §5.11 labels `audit` "shared". The import-linter layers now put `audit` below every module, above `db`. `audit` itself imports nothing from the application.
2. **The permission decision runs before the request is parsed.** Review of the I-2 matrix test showed that a refused caller received validation errors (422) for a malformed body before the 403. The decision for every operation without a resource loader now runs in the request hook, after authentication and CSRF, so a refused caller learns nothing from validation (AC-03.4).
3. **The global local sign-in switch and the OIDC client are environment settings** (`ARGOS_LOCAL_LOGIN`, `ARGOS_OIDC_*`). The approved schema has no table for them and architecture §17.4 puts infrastructure settings in the environment, so changing them needs a restart. The sign-in page asks the public `GET /auth/methods` what to offer; with local sign-in disabled, the local form sits behind a "break-glass sign-in" disclosure.
4. **OIDC HTTP uses the standard library.** Authlib supplies PKCE and token helpers, and its JOSE library (joserfc, installed with Authlib) verifies the ID token. Authlib's own HTTP clients would add `requests` or `httpx`; `urllib` with a 10-second timeout and an HTTPS-only check avoids that dependency. The flow's state, nonce and verifier travel in a signed, HttpOnly, `SameSite=Lax` cookie that expires after 10 minutes.
5. **Field encryption.** `ARGOS_FIELD_KEYS` holds AES-256-GCM keys as `id:hex`, the first current, so keys can rotate. TOTP secrets are bound to their user; the OIDC client secret is stored encrypted in the environment file (`ARGOS_OIDC_CLIENT_SECRET_ENCRYPTED`), produced by the new `argos-encrypt-secret` command (architecture §17.3).
6. **TOTP details.** Six digits, 30-second steps, SHA-1 (what authenticator apps support), one step of drift either way. A local session of a user holding the Administrator role can only enrol, verify, read itself and sign out until it proves a code; this also applies at once to a signed-in user who is granted the role. Guessing is throttled per user with the sign-in policy.
7. **An Administrator "Reset TOTP" control** was added to the user page. UI design §10.2 does not list it, but without it a lost authenticator locks an Administrator out except through the break-glass account. It removes the secret, ends the user's sessions and is audited.
8. **Guards against lock-out.** An Administrator cannot deactivate themselves or remove their own Administrator role. The break-glass account cannot be deactivated or lose local sign-in.
9. **Fixed after creation:** a unit's type, a department's college and a program's owning unit, because merging and reorganizing are post-MVP (ORG-001; ORG-003 partial).
10. **A new program gets no category set in I-2.** `category_set` needs an effective term, which may not exist when a program is created, and the categories are edited on the program page delivered by I-3 (S-14). I-3 creates the initial MR-44 set. Nothing uses categories before reports (I-7).
11. **Settings in I-2 are institution-wide** and take effect from a term, never a session. Program and outcome overrides of the target measures come with PLOs in I-3 (AC-07.3, AC-07.5).
12. **An outcome's text can be corrected only while no PLO has adopted it**, because adoption copies the text (AC-09.2). A changed outcome set is a new framework version, and no operation adds an outcome to, or removes one from, a recorded version (REV-031 I2-001, §11).
13. **Unlinking an identity ends all of the user's OIDC sessions**, because a session does not record which identity opened it.
14. **Email matching for linking is case-insensitive** (the database collation), and must match exactly one active user.
15. **The session response gains `totp_required`** (`"enrol"`, `"verify"` or null).
16. **The Admin area is loaded on first use** (route-level code splitting, UI design §16). This keeps the main bundle under 500 kB.

## 6. Assumptions

- The OIDC callback is `/api/v1/auth/oidc/callback` on the application's host, registered with Authentik as the redirect URI.
- Authentik provides `email` and `email_verified` claims when email linking is enabled.

## 7. Known Limitations

- **No QR code for TOTP enrolment.** The setup key (grouped in fours) and the `otpauth://` link are shown; a QR code needs a dependency. Most authenticator apps accept a typed key.
- **OIDC is not yet tried against a live Authentik.** The claim check is verified against the test provider; the provider demonstration is I-12 (plan §10.2b).
- **Changing the global local sign-in switch or OIDC settings needs a restart** (§5, item 3).
- **The audit search filters by user ID**, not name; results show names.
- **Instructor accounts created by Directors** (AC-01.2) are I-4, where sections exist.
- **Firefox end-to-end tests run only in CI**, as in I-0.

## 8. Outstanding Questions and Actions for the Owner

- **Nothing to run.** I ran `make dev-env` during development: it added the new `ARGOS_FIELD_KEYS` line (a random development key) to the existing `deploy/dev/.env` and changed nothing else. No database reset is needed, because I-2 has no migration.
- No new Q- or PD- items.

## 9. Recommended Next Steps

1. **Codex:** review I-2.
2. **Owner:** approve I-2 and its merge into `main`.
3. **Development agent:** I-3 (curriculum) once I-2 is approved.

## 10. CI Result

| Run | Commit | Backend | Frontend | End-to-end (Chromium and Firefox) |
|---|---|---|---|---|
| 47586814586 | `e2f7973` | Passed | Passed | Passed |
| 47599108777 | `048bcce` (REV-031 revision) | Passed | Passed | Passed |

Every I-2 check passes in CI (definition of done, §10.1, item 2), including the Firefox end-to-end tests.

## 11. Revision for REV-031

Codex's review (`docs/reviews/REV-031-I-2.md`) raised two findings. Both are accepted; see `docs/reviews/REV-031-RESPONSE.md`.

| Finding | Correction |
|---|---|
| I2-001 (High): existing framework versions could gain outcomes | Removed `add_outcome()` and `POST /frameworks/versions/{id}/outcomes`. A changed outcome set can only be recorded as a new version (DA-05). |
| I2-002 (Medium): a planned term's sequence could not be edited in the screen | The Terms screen has an Edit action. Sequence is editable only while the term is planned, the save sends `If-Match`, and a stale save shows the conflict guidance (AC-05.4, UI design §10.4). |

After the revision:
- backend: 339 passed (2 new); `make lint-backend` clean;
- frontend: 28 passed (3 new); ESLint and `tsc` clean;
- Chromium end-to-end: 6 passed, with axe on the term edit form.

The OpenAPI document and the generated types are regenerated.

CI run 47599108777 at `048bcce` passed every job, including the Firefox end-to-end tests (§10).
