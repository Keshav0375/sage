# E1 epic review D: security across tickets, commit 9fa3233

Verdict: **PASS**. No blocking or major defect found. Three minor findings. The claim "tenants stay apart, roles get only their arch grants" was not falsified by code reading. "Logs no secret or question text" holds except for F1, F3 and the known driver-exception item.

Method: static reading of R plus one SQLAlchemy string check and gitleaks. No database, no container, no web. No product route uses `get_principal_session`, `Retriever` or the cache yet, so checks 2, 4 and 6 are about code that a later epic calls.

## Findings (new)

**F1. minor. A failed migrate logs the SCRAM verifier of a role. Can happen now.**
`backend/src/entrypoint.py:72-80` logs `str(exc)` and `redact()` (line 42) removes only `DB_PASSWORD`. The statement built at `backend/migrations/versions/0003_roles_rls.py:263-285` holds `PASSWORD '<verifier>'`, and SQLAlchemy puts the statement in the exception text (checked: `hide_parameters=True` still prints `[SQL: ALTER ROLE ... PASSWORD 'SCRAM-SHA-256$4096:x']`).
Failure: the admin lacks ADMIN OPTION on an existing role, `ALTER ROLE` fails, and the log then holds material for an offline guess of that role's password (low risk with random passwords).

**F2. minor. `LANGFUSE_HOST` skips the URL check. Can happen now, only by operator configuration.**
`backend/src/config.py:163`, validator list at `config.py:234` does not name it; `backend/src/observability/tracing.py:316` logs it.
Failure: `http://remote-host` sends the Langfuse secret key in clear text, and `https://user:pass@host` writes the password to the log. All other outbound URLs refuse both.

**F3. minor. `X-Request-Id` is taken from the client without a length or format check. Can happen now.**
`backend/src/observability/logging.py:42-47` binds it to every log line of the request and echoes it.
Attack: a caller puts a long string, PII or a token in the header and it is written to the logs on every line. JSON rendering prevents line forging.

## 1. Effective grants after 0005, against arch 5.4

Sources: 0003:76-97 (`_GRANTS`), 0004 (no grant), 0005:23-31. S/I/U/D = SELECT/INSERT/UPDATE/DELETE.

| Object | fa_app | fa_worker | fa_eval | Against arch 5.4 |
|---|---|---|---|---|
| chunks, documents, document_versions | S | S I U D | S | match |
| tenants | S | S(id, corpus_epoch, active_embed_gen), U(corpus_epoch, active_embed_gen) | S | match; worker column S is needed for the UPDATE, not spelled out in arch |
| users | S | - | S | match (policy `users_update_admin` exists but fa_app has no UPDATE: inert; arch 05-1 mentions admin UPDATE, 5.4 does not grant it: narrower) |
| embedding_generations | S | S(gen, model_id, dim, status), U(status) | S | match; 0005 column S not spelled out in arch |
| conversations, messages, turn_events, feedback | S I U | S on messages only | S | match |
| answer_cache | S I U | D, S(tenant_id, cache_key, source_document_ids, expires_at) | S | worker column S wider than the text "DELETE", needed for DELETE with WHERE |
| outbox | S I U | S U | S | match |
| langfuse_usage | S I U | - | S | match |
| llm_ledger | S I | - | S | match |
| ingest_jobs, quarantine_items | - | S U | - | match "read/update" (no INSERT: known, E4) |
| erasure_ledger, erasure_proof, eval_scores | - | I | - | match |
| alembic_version, v2_documents, v2_chunks, suitability_rules | - | - | - | match; legacy `finadvisor_app`/`finadvisor_service` (NOLOGIN, 0001:79-98) keep their old grants on the three renamed tables; the four roles are not members |

| Attribute | fa_owner | fa_app | fa_worker | fa_eval |
|---|---|---|---|---|
| LOGIN | yes | yes | yes | yes |
| SUPERUSER, BYPASSRLS, CREATEDB, CREATEROLE, REPLICATION | no | no | no | no (0003 clears them on existing roles; `db/rls.py` refuses the start otherwise) |
| member of another role | 0003 grants none (the RDS admin becomes a member OF fa_owner, documented) | none | none | none |
| owns objects | all public tables | no | no | no |
| schema public | USAGE, CREATE | USAGE via PUBLIC | same | same |
| database TEMPORARY | owner only as granted to PUBLIC: revoked | revoked, verified by `_TEMPORARY_GONE` | same | same |

Sequences: the migrations create none. Functions: no SECURITY DEFINER and no own function; only extension and built-in functions with the default PUBLIC EXECUTE (`erase_subject` is not built yet). Default privileges: none set. PUBLIC: database CONNECT and schema USAGE stay.

## 2. RLS policies: OK
- ENABLE + FORCE: `_RLS_TABLES` (0003:47-70) plus `v2_chunks` from 0001 covers every table of 0001-0005.
- Every (role, table) with a grant has a policy for the needed command (0003 `_policies`, 0005).
- `users_lookup` (0004:22-25): tenant = `app.tenant_id` AND `idp_sub` = non-empty `app.idp_sub`. It adds at most the one row of that sub. Both values come from the verified token, bound, transaction-local (`auth/principal.py:30-35, 92-97`). After commit the setting is '' and `nullif` gives no row.
- `app.tenant_id` unset raises; after a tx-local use on a pooled connection it is '' and the `::uuid` cast raises. Fail closed.
- `register` (`retrieval/generations.py`, `owner_sql`): NO FORCE and FORCE are inside one BEGIN/COMMIT, the ALTER holds ACCESS EXCLUSIVE, an error rolls both back; the table is global, not tenant data. Inlined values are type and regex checked.
- fa_eval: RESTRICTIVE pins on all tenant tables with a grant. `llm_ledger`, `langfuse_usage`, `embedding_generations` have no tenant column, so no pin is possible.
- Note (later epic, not a finding): a user can insert a `turn_events` row with another turn's `turn_id` under own `user_id` (no FK). The victim cannot see it; it can only occupy the PK (tenant, turn, seq), which needs the turn UUID.

## 3. Identity: OK
`auth/jwt.py`: `ALGORITHMS=["RS256"]` (line not header driven), `kid` required, only RSA keys cached, `audience` = client id with `strict_aud`, `issuer`, `require exp/iss/aud/sub`, no leeway, `token_use == "id"`, tenant claim must be a UUID. `custom:role` is never read. Role, tier, jurisdictions come from `users` (`principal.py:100-116`). Wrong cell: `principal.py:142-144`, after the cache, so cached principals get 421 too; only the lookup query runs before it. JWKS URL must be https (localhost excepted).

## 4. SQL strings: OK
- `principal.py:31`: constant tuple of setting names.
- `generations.py`: `_CHILDREN`/`_UNBUILT` constants; `owner_sql` values type/regex checked; index name is bound in `_VALID_INDEX`.
- `retriever.py` `statement`: `int(gen)` from `tenants.active_embed_gen`; leg names constant; query, as_of, embedding bound.
- 0003: role names and ids are code constants; `scram_verifier` is digits and base64; table names through `%I`; `current_database()` through `%I`.
- `answer_cache.py`, `db/rls.py`: constants with binds. Scripts: no SQL.

## 5. Logs and traces: OK except F1, F3 and the known item
- Auth: `auth_rejected` reasons are fixed strings or exception class names. JWKS, readyz, startup role check, tracing, S3 cache: type only.
- Voyage: errors hold a status or class name; raised `from None`; key is checked printable.
- Spans are sensitive by default (input and output dropped); SpanMasker redacts the metadata. No caller creates spans yet.
- Settings errors: `hide_input_in_errors`, names only. Scripts print reports and error codes, not tokens (spike `main` prints an error code only; report content of `token_claims` not opened: not checked).
- Known (HANDOFF "do not log driver exception text"), not counted: `main.py:144, 158-160, 184` log `str(exc)` and tracebacks. The fix belongs in these existing handlers, not only in new API tickets. `hide_parameters` does not cover asyncpg argument errors, which can quote a value (not reproduced). PostgreSQL leaves row and key details out of errors on tables where RLS applies (from knowledge, not tested).

## 6. Answer cache: OK for tenant, tier, jurisdiction
Key (`answer_cache.py:58-93`): question, tenant, tier, sorted jurisdiction set, acl_version, own and public corpus_epoch, as_of, embed_gen, prompt_version, model; canonical JSON, sha256. PK and policy are per tenant (`answer_cache_app`, WITH CHECK refuses the public tenant). `refetch_cited_chunks` re-reads under RLS and filters validity.
- The key has no role (and arch ADR-048 lists none). If E2/E3 make the answer text depend on the role (ADR-036 role policy), add the role to the key.
- The history gap is known (HANDOFF).
- `get` returns the answer before the re-check; the caller must call `refetch_cited_chunks` (documented in the docstring).

## 7. Secrets: OK
gitleaks (`/opt/homebrew/bin/gitleaks`, repo `.gitleaks.toml`) on R: `gitleaks git --log-opts=HEAD` 116 commits, no leaks; `gitleaks dir` no leaks. `.env.integration` holds labelled demo values only. Compose: ports bind to 127.0.0.1, `api` logs in as `fa_app` and gets no owner or admin password.

## Not checked
No live database (grants and policies are read from the SQL; the integration tests were not run or reviewed). CI workflows only for the scanner step. `Dockerfile`, `backend/db/schema.sql` beyond grants, `ids.py`, `pii` patterns beyond logging, dependency vulnerabilities. Real Cognito behaviour.
