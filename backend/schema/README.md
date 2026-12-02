# Column catalogue (database design §11)

`column_catalogue.csv` lists every column of the schema with its privacy class. The
schema test fails if a column exists without an entry, or an entry has no column, so a
new column cannot be added without a reviewed classification.

| Class | Meaning | Purge treatment (§7.2, §7.3) |
|---|---|---|
| `evidence_value` | Scores, counts, distributions, fingerprints, eligible counts, snapshot contents | Deleted, or the snapshot reissued |
| `free_text_unit` | Reasons and comments about a reporting unit | Cleared |
| `free_text_finding` | Finding bodies | Deleted, or replaced by the fixed notice (D-104, D-105) |
| `free_text_audit` | Audit reasons | Not allowed on events about a unit (CHECK) |
| `audit_values` | Previous and new values in the audit | Identifiers only; never evidence values or free text (DB-07) |
| `codes` | Codes and fixed reasons | Deleted with their row |
| `system_text` | Text written by the system, never typed | — |
| `label` | Names of instruments, components and groups | Kept; forms warn against statistics (§7.3) |
| `descriptive` | Names and outcome texts outside any reporting unit | — |
| `secret` | Hashes and ciphertexts | — |
| `staff_identity` | Staff account identity (never a student) | — |
| `structure` | Keys, foreign keys, enumerations, flags, dates, configured values | — |
