# E1-T4 identity: what later tickets build on (backend/)

## Principal (`from src.auth.principal import Principal`, frozen dataclass)
tenant_id: UUID (token custom:tenant_id), user_id: UUID (users.id, NOT the sub), sub: str,
role: str, tier: int, jurisdictions: tuple[str, ...]. role/tier/jurisdictions come from `users`;
the token's custom:role is never read.

## Dependencies (same module)
- `get_principal(request) -> Principal`: 401 UNAUTHENTICATED, 503 UNAVAILABLE (arch 06 envelope).
- `get_principal_session -> AsyncSession`: every transaction of it gets app.tenant_id, user_id, role,
  tier, jurisdictions (tx-local, via after_begin). No auto-commit: the route commits.
  `async def route(db: AsyncSession = Depends(get_principal_session))`
  Outside a request (streaming task, own session) call `scope_session(session, principal)` first.
- `app.state.auth` = build_auth(settings) (None without Cognito settings: 503), `app.state.db` = sessionmaker.
- Cache: (tenant_id, sub), PRINCIPAL_CACHE_TTL_S 60; revocation waits up to that. Misses not cached.
- Logs: `tenant_id` + `user_hash` only (contextvars, and request.state.log_ids for the access log).
- Policy users_lookup (migration 0004) needs app.idp_sub; only the lookup sets it.

## Valid token in a test (tests/helpers/cognito.py; see tests/integration/test_principal.py `running_api`)
    monkeypatch.setenv each of cognito.ENV, then auth = build_auth(Settings(_env_file=None))
    key = make_key("kid-1"); auth.verifier.jwks.client.fetch_data = FakeJwks([key]).fetch
    app = create_app(); app.state.auth = auth; app.state.db = build_engine(settings)  # DB_USER=fa_app
    token = sign(key, claims(tenant_id, idp_sub))   # header "Authorization: Bearer <token>"
The users row needs that tenant_id and idp_sub.

## E1-T11 home_cell (421 WRONG_CELL)
In src/auth/principal.py: read home_cell in `_load` (join tenants; policy tenants_select allows the
own tenant with the lookup's settings), keep it on Principal, check it in `get_principal` after the
cache. Add the error to errors.py and `_AUTH_ERRORS` in src/main.py.
