---
name: review-security
description: How to review a FinAdvisor diff for leaks across tenants, secrets, injection and unsafe exposure, with evidence.
---

# Review: security

Controls and threat list: `context/finadvisor/arch/deep-dive/08-security-and-privacy.md#81-owasp-llm-top-10-2025-mapping`
and `context/finadvisor/arch/deep-dive/08-security-and-privacy.md#85-leak-path-controls`.
Tenant isolation in SQL: `sde:review-database`. Model output: `sde:review-ai`.

## Probes

| Check | How | Evidence |
|---|---|---|
| Secrets | run `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact`; read new env, fixtures, cassettes, compose, Terraform | file and line, never the value |
| Secret in output | errors, reprs, logs and URLs that could hold a key or password | the path that prints it |
| Identity spoofing | tenant, user, role, tier or `as_of` taken from a body, query, header or the model | request that changes scope |
| Authorization | each new route: no token, wrong user's id, wrong tenant, wrong cell | expected 401, 404, 421 vs actual |
| Text leak | new log, span, metric, event or error holds content (rule: `sde:code-observability`) | `path:line` and the field |
| Injection | SQL, shell, path, URL or markdown built from outside input | the input and the sink |
| Outbound requests | a new host, redirect following, user-controlled URL, http outside the local list | the URL source |
| Unbounded use | missing timeout, size limit, retry cap or budget reservation | the request that costs without limit |
| Exposure | new public path, port not on 127.0.0.1 in compose, security group wider than the chain | the rule line |
| CI trust | secret in a PR job, `pull_request_target`, unpinned action, write permission | workflow line |
| Dependencies | lock file changed: `pip-audit` (commands in `docs/ci.md`), `npm audit` | advisory id and package |
| Images | Dockerfile changed: `trivy fs --scanners vuln,misconfig --severity HIGH,CRITICAL --ignore-unfixed .` | finding id |

A tool that is not installed: say "not run: <tool>"; do not call it clean.

## Severity

blocker: data readable across tenants, tiers or jurisdictions; secret in git or logs;
unauthenticated access; unverified model text reaching a user; an unbounded paid call.
fix: a control of the arch missing on a new path, without a test.

## Evidence

Give the attack in one line: who sends what and gets what. Prefer a failing test or a request
against the local stack. Cite the arch control it breaks.

## Not a finding

- Demo values the repo marks as throwaway (`.env.integration`, test `TEST_ENV`, CI
  run-id passwords) and the allowlisted probe marker in `.gitleaks.toml`.
- Plain http inside compose or on localhost; HTTP from the demo internal ALB to Kong (stated
  ASSUMPTION in 8.3); CloudFront to demo ALB over http.
- A control owned by a named later ticket, when the diff opens no path that needs it now.
- A documented accepted risk: fail-open request limits when Valkey is down; no WAF rate rule in
  the demo.
- The existing pip-audit ignores before their expiry date.
- Generic hardening with no path from an attacker to harm.
