# Q178 S2w B3d-1 fix round 3 (Codex r3 = CHANGES REQUIRED, msg_ae8cf3a05a3c, all MEDIUM, all in D41 scope)

Ceiling 1070 (now 978). Lean, no advice (fix cycle). Same D41 threat model. Smallest change per item;
no new mechanisms, no refactors. One test per item that fails without the fix.

1. :2136-2141 keeps inner "nothing was published" text from :1514-1517 / :1774-1779 after an earlier
   file landed. Once `written` is non-empty, strip/replace that phrase so the message only says what
   landed (names) and what failed.
2. :2291-2296 misses a real fstat/fchmod OSError from :1642-1648 (_finalise_dir) and omits landed paths.
   Catch OSError there too and name every landed path.
3. :1976-1994 succeeds silently when the work-dir rmdir fails, leaving scratch that the next main run
   refuses. Make the run report it (non-zero exit / DeriveError naming the leftover path and saying the
   files landed), so the owner knows to remove it.
4. :2197 the scratch scan runs in reviewer mode, breaking fbdabae parity. Gate it to main mode.

Report numstat vs fbdabae, then request install.
