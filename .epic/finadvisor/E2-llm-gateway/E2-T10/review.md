verdict: PASS
sha: 6ec3af414df7c32c040329527408c15b525f5c08 (diff 122d042..6ec3af4)

No blocker or fix finding stands. The notes below do not fail the ticket.

| lens | result | report |
|---|---|---|
| review-code | PASS | research/review-code.md |
| review-security | PASS | research/review-security.md |
| review-infra | PASS | research/review-infra.md |
| review-database | PASS | research/review-database.md |

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| note | backend/src/config.py:259 | `VALKEY_URL` may carry a query string, which overrides the client's arguments | `?socket_timeout=9` removes the 50 ms limit; `?ssl_cert_reqs=none&ssl_check_hostname=false` turns TLS checks off. Operator config only; `.env.example:49-50` forbids it. Confirmed: valkey `asyncio/connection.py:1036` applies the URL options last | security, code |
| note | backend/src/config.py:259 | a password that is not percent-encoded and starts with digits can pass the validator | `redis://u:12/x@h` boots with host `u`, so every call is a miss. `redis://u:12?db=SECRET@h` fails at boot with part of the password in the traceback. Needs that exact password form, and no outside attacker can cause it | security |
| note | backend/src/cache/answer_cache.py:145-152 | `put` raises on citations that are not JSON-safe | `chunk_id` as a UUID object, or a date in a citation, raises in the caller. Not a Valkey failure; the ticket wants the raise for a missing `chunk_id`, and the Postgres version raised too | code |
| note | backend/migrations/versions/0006_drop_answer_cache.py:22 | the drop takes a short AccessExclusiveLock on `tenants` | a long transaction on `tenants` makes the migration wait, and new readers queue behind it | database |
| note | .github/workflows/ci-backend.yml:167 | the CI service runs on server defaults, not 128mb and volatile-lru | no current test depends on it; the compose check covers the real settings | infra |
| note | backend/pyproject.toml:71, CLAUDE.md:77,105 | service lists do not name Valkey | stale text only | code |

## The three risks

- **Cross-tenant: not broken.** On a real Valkey, tenant B with A's hash gets `None`. After A's call timed out or was cancelled with the reply still on its way, B on the same client got B's answer. A 2400-round fuzz gave 0 wrong-tenant answers. I read the library source: a timeout, an OSError or a cancel closes the connection (`asyncio/connection.py:524-543, 594-612`), and unread data forces a reconnect (`:1109-1129`). There is no caller of `get` or `put` outside the tests yet; E2-T11 must pass `Principal.tenant_id`.
- **Failure and log: not broken.** No Valkey failure left `get` or `put`. The log entry has only `operation`, `error_type`, `event`, `level`, `timestamp`; the library logged nothing. A cancelled task still raises CancelledError, which is right.

  | case | error_type |
  |---|---|
  | refused connection (get, put) | ConnectionError |
  | timeout (get, put) | TimeoutError |
  | server error reply, also one that quotes key, answer and password (get, put) | ResponseError |
  | unparsable value (get) | ValidationError, or ValueError for a bad chunk id |

- **0006 downgrade: not broken.** The catalog of `answer_cache` at 0005 (columns, constraints, owner, RLS, policies, grants with grantor) has 0 diff lines before and after, as superuser, as `fa_owner` and as a non-superuser member of it; the full `pg_dump` too. The step-by-step downgrade to base ran clean with rows present, and `fa_app` isolation holds on the rebuilt table.

## Acceptance criteria

1 to 6 are met. 7 is met locally: 126 integration tests passed with 0 skipped, and with Valkey missing the cache tests fail instead of skipping. The GitHub job is proven only by the PR run.
Also run: 596 unit tests, ruff, format, mypy, 67 CI script tests, actionlint, full `check_compose.sh` (exit 0), gitleaks, pip-audit. Breaking the code in 10 ways turned the matching test red each time.

## Dropped findings

- None. Each lens reported notes only. I kept the two `VALKEY_URL` notes at `note` and not `fix`: criterion 5 is met, the query string is documented as forbidden, plan.md puts it out of scope, and only the operator sets the value.

## Follow-ups (real, but outside this ticket)

- E8-T12 (ElastiCache, the first URL with a password) or earlier: refuse `parts.query or parts.fragment or "@" in parts.path` in `_valkey_url_safe`. One line closes both `VALKEY_URL` notes.
- E2-T11: XREAD needs its second client, and BLOCK must be shorter than the socket timeout; BLOCK equal to it raises TimeoutError (measured at 0.5 s), so BLOCK 15000 with `socket_timeout_s=15` would too. Pass citations as `model_dump(mode="json")`. Close the second client at shutdown.
- E2-T14: INCR + EXPIRE in one MULTI works on `app.state.valkey`; catch `ValkeyError` to fail open and log the class only, because pipeline errors can quote the key.
- `check_image.sh` is red on the base too: the same 41 failing names on 122d042 and 6ec3af4 (follow-ups/E2-T10-check-image-red-on-master.md is right).

## Not checked

- The GitHub `backend-integration` job; TLS and RBAC against a real ElastiCache; an image vulnerability scan; the checks of `check_image.sh` after its pytest step.
