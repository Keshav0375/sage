PASS
verdict: PASS
sha: 6ec3af414df7c32c040329527408c15b525f5c08 (diff 122d042..6ec3af4)

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/config.py:259 | The validator accepts a query string. The rest of a mis-encoded password can land in it, and valkey-py's chained parse error quotes it | Operator sets `redis://u:12?db=Zq9SEC@h:6379/0` (password `12?db=...`, unencoded). Settings accepts it, build_valkey raises at startup, the traceback holds `ValueError: invalid literal for int() with base 10: 'Zq9SEC@h:6379/0'`. Needs a contrived password and no outside attacker, so not rated fix | reject `parts.query or parts.fragment or "@" in parts.path` in the validator (one line, also closes the next two) |
| note | backend/src/cache/valkey.py:24 | A URL query overrides the client kwargs, including TLS checks. Only a comment in .env.example forbids it | `rediss://u:p@h?ssl_cert_reqs=none&ssl_check_hostname=false` boots with verification off (probe: chk=False). Operator config only | same line as above |
| note | backend/src/config.py:259 | A password that starts with digits then "/" or "#" passes validation | `redis://u:12/x@h:6379/0` boots with host='u', port=12: every call is a miss, the user name is looked up as a host. No password is sent or logged | same line as above |

Scripts (scratch, may be removed by a reboot): /private/tmp/claude-501/s/498598513722/scratchpad/sec/probe.py, race.py, url.py, chain.py. Run each with
`python3 -I .../worktree.py --slot integration run E2-T10 -- bash -c "cd backend && PYTHONDONTWRITEBYTECODE=1 poetry run python <script>"` (VPORT = port of a throwaway Valkey with the compose image digest).

## Captured log entries (real configure_logging output, stdlib root at DEBUG)

| case | op | entry (timestamp cut, level=warning) |
|---|---|---|
| refused connection | get, put | {"operation": "get"/"put", "error_type": "ConnectionError", "event": "valkey_error"} |
| timeout, silent server | get, put | {"operation": ..., "error_type": "TimeoutError", "event": "valkey_error"} |
| timeout during AUTH | get, put | same, TimeoutError |
| wrong password / AUTH refused | get, put | error_type "AuthenticationError" |
| WRONGTYPE (real server) | get (SET overwrites any type, so no put case) | error_type "ResponseError" |
| -ERR reply quoting key, answer, question, password (fake server) | get, put | error_type "ResponseError" |
| OOM reply (maxmemory 1) | put | error_type "OutOfMemoryError" |
| unparsable: "{not json ..." and b"\xff\xfe" | get | error_type "ValidationError" |
| unparsable: chunk_id not a uuid | get | error_type "ValueError" |
| ?protocol=3 / ?bogus_option=1 / ?ssl_cert_reqs=none on redis:// | get, put | "ValueError" / "TypeError" / "TypeError" |

Exact sample: `{"operation": "get", "error_type": "ConnectionError", "event": "valkey_error", "level": "warning", "timestamp": "2026-12-30T11:38:45.525649Z"}`. Every entry has only these five fields.
In all log lines: key=False, question=False, answer=False, password=False. Stdlib capture held one line only, `STDLIB asyncio DEBUG Using selector: KqueueSelector`; valkey logged nothing.

## Checked and fine
- Cross-tenant, real Valkey: A put, A get hits, B get with A's hash is None; the only key is `fa:ac:00000000-...-000a:abab...`. B with key "../{A}:{hash}", "x:{A}:{hash}", "*" is None (the fixed tenant uuid prefix comes first).
- Connection reuse, delayed proxy (race.py): A timed out, and separately A was cancelled, both after the command reached the server; the connection was disconnected (connected=False), the late reply arrived, B on the same client and same Connection object got ANSWER-B.
- Random fuzz over the same proxy, db 0 and 1 with AUTH (so SELECT and handshake are hit), 2400 rounds, concurrent tasks, random cancel and pool disconnect: 3785 correct hits, 364 misses, 636 cancelled, 0 wrong-tenant answers, 0 connections left in use. The proxy printed reset/pending-task noise at disconnect; it is the harness.
- valkey 6.2.0 source agrees: read_response and send_packed_command disconnect on timeout, OSError and BaseException; ensure_connection reconnects a connection that has unread data.
- VALKEY_URL: bad scheme, bad port, port out of range, empty, no host, unencoded "/", "#", "?", "[": Settings ValidationError with fixed text, secret not in the full traceback. "@" unencoded parses correctly. repr/str/model_dump/model_dump_json of Settings and repr of client and pool do not hold the password.
- build_valkey startup errors: bad db, bad socket_timeout, max_connections=-1, leading space or tab in the scheme: message has no password (exception: the first note).
- TLS: verify_mode=CERT_REQUIRED, check_hostname=True, also for "REDISS://". Untrusted CA: CERTIFICATE_VERIFY_FAILED; trusted CA with wrong name: IP address mismatch; in both, 0 bytes reached the server (AUTH not sent). Trusted and matching: handshake passes (the later timeout is the fake server).
- put errors outside the try (missing chunk_id, bad uuid, unserialisable value): KeyError 'chunk_id', "badly formed hexadecimal UUID string", "Object of type object is not JSON serializable": no content.
- No caller of get/put outside tests yet, so no request value can reach tenant_id today.
- compose: Valkey port bound to 127.0.0.1; no password inside compose is the stated demo setup.
- gitleaks 8.30.1, `gitleaks git --log-opts=122d042..6ec3af4 --config .gitleaks.toml --redact`: "2 commits scanned." / "scanned ~25009 bytes (25.01 KB) in 61.6ms" / "no leaks found".
- pip-audit 2.10.1 (via uvx, poetry 2.1.2 export of the lock, --strict, the two CI ignores): "No known vulnerabilities found, 3 ignored". The lock has valkey==6.2.0.

## Not checked
- Migration 0006 downgrade RLS/grants against a real Postgres: read once, it matches the 0002/0003 text seen; not run (database review's lens).
- Repo tests (unit, integration, compose): not run; the probes above drive the code directly.
- TLS against real ElastiCache: none exists (UNVERIFIED).
- trivy: no Dockerfile changed. Log output of a future chat route: it does not exist yet.
