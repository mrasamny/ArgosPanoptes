# Offline common and breached password list (AC-02.2; architecture §12.1)

`common_password_sha256_64.bin` is a sorted array of 8-byte prefixes of the SHA-256 of
each lower-cased password of **12 or more characters** from these SecLists files
(MIT License, Copyright (c) 2018 Daniel Miessler):

- `Passwords/Common-Credentials/Pwdb_top-10000000.txt`
- `Passwords/Common-Credentials/100k-most-used-passwords-NCSC.txt`
- `Passwords/Common-Credentials/xato-net-10-million-passwords-1000000.txt`

Shorter passwords are refused by the length rule anyway, so they are not stored. The
list is checked locally: no password or hash ever leaves the server. A 64-bit prefix
makes a false match on a strong password vanishingly unlikely (about 7 × 10⁵ entries
against 2⁶⁴ values).

Regenerate with `tools/build_password_list.py` when the sources are updated.
