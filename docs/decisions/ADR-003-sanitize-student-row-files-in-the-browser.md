# ADR-003: Sanitize student-row files in the browser

| Field | Value |
|---|---|
| Status | **Accepted** by the owner with Phase 4 approval (D-101; `docs/architecture/ARCHITECTURE.md` v1.0) |
| Date | 2026-11-29 |
| Deciders | Owner (approval); Claude Code (proposal) |

## Context

Canvas exports contain student identifiers. AC-13.11 (SRS v1.4) requires in-memory server processing with no disk spooling, plus deployment controls for swap and crash dumps. D-041 prefers client-side sanitization and leaves the decision to Phase 4.

## Decision

Parse, de-identify, classify (R-02), count eligibility, select attempts (D-089), pair maxima and tabulate frequencies **in the browser**, in a pure TypeScript adapter library.

**What reaches the server:**
- only a versioned **anonymous evidence payload**, or a withheld notice;
- there is **no file-upload endpoint**: bulk administrative CSVs are also parsed client-side into JSON rows.

**What the server does:**
- validates the payload strictly;
- refuses distributions for units below 5 eligible students;
- computes fingerprints;
- never logs evidence request bodies.

## Alternatives Considered

- **Server-side in-memory processing** (the SRS wording). Identifiers transit and are processed on the server. It needs controls on spooling, worker memory, swap, crash dumps and proxy buffers. It adds a ZIP and XML attack surface to the server.
- **A hybrid** (parse on the server, sanitize on the client). This has the costs of both.

## Consequences

- **Gains:**
  - identifiers never reach the server;
  - NFR-TST-002 becomes simpler to demonstrate;
  - the server has no parsing attack surface.
- **The server cannot verify row-level processing.** This is accepted because it equals the approved manual-entry trust (AS-07); the eligibility basis is recorded and audited.
- **The SRS was aligned.** AC-13.11 and AC-13.12 were reworded in SRS v1.5 (D-093).

## References

D-041, D-086, D-087, D-089; AC-13.3, AC-13.11, AC-13.12; NFR-SEC-004, NFR-SEC-006; spec §5.11.4, §5.11.5
