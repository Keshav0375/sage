# E1-T10 review fixes (epic review findings 1 and 6, first bullet)
Changed: flip test also rolls back under queries; new all-or-nothing `activate` test; `jobs migrate` failures log sqlstate, revision and line, no message or statement; `redact` removed; log assertions in test_rls_roles.py and counts in test_service_gate.py followed. generations.py unchanged.
PR: https://github.com/Keshav0375/FinAdvisor/pull/472 MERGED, merge commit 2f689497e8520bf687cac15c0e1c214523b9d65e; CI, epic-flow and ticket-title checks all green.
Shipped sha: 3509efd4faddb2eec3bb1e66299e4c62ab4a106b. Verifier a66bb65e514164bd5: GREEN. One fix round (host/port/database assertions).
Tests: unit 589 passed, integration 127 passed, 0 failed, 0 skipped.
Mutations, all failed their test: rollback lock, pointer, no-op, self-commit; no savepoint; activate commits; message logged; revision lookup removed; traceback logged; deepest frame; host/port/database removed.
Issue #388 CLOSED, card Closed.
Guard refusal in ship: "rm -r/-f deletes without recovery. Move the files to ~/.Trash instead, or ask Keshav." PR then opened with an inline body; nothing deleted; /tmp/pr_body_E1T10.md may remain.
Open: operators no longer see the migrate error message text.
Open: the Postgres server log can still keep a failed ALTER ROLE verifier (unchanged here).
Open: Ctrl-C during error handling could print the chained statement (theoretical, not reproduced).
Open: `mypy .` in backend reports 11 errors (scripts/ layout); CI runs `mypy src/` only.
Open: 4 unit tests fail when the Makefile's integration env is exported; they pass in a clean env.
