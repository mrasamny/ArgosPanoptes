"""The purge ledger (BR-R08; ADR-009; architecture §9.1): its record files, chain checks,
`head`, mirror and the signed statements staging returns (receipts and restore heads).

This package works on files only. It imports nothing from the application, so the staging
collector can use it without a database, and it never needs the ledger key to check a chain
(REV-019 ARCH-005-01): the key is used only to write payloads and to authenticate them.
"""
