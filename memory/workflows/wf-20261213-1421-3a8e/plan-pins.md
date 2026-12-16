# plan-pins (read 2026-12-14)
1. JWT: PyJWT 2.15.1 (2026-09-28, py>=3.9). PyJWKClient caches JWK set by default (cache_jwk_set=True, lifespan=300). https://pypi.org/project/PyJWT/ ; osv.dev lists many 2026 CVEs, mostly fixed by Sep-Oct 2026 releases (JWKS fetch amplification CVE-2026-101917, redirects CVE-2026-102267, iss partial match CVE-2024-53861). Pin >=2.15.1, use algorithms=["RS256"] only, never HS*.
   joserfc 1.8.0 (2026-11-03): 6 CVEs 2025-11..2026-10 (DoS, empty HMAC key); no built-in JWKS fetch/cache (UNCONFIRMED; you fetch keys yourself).
   python-jose 3.5.0 (2025-05-28): no release for 18 months, CVE-2024-33663 guard bypass re-filed 2026-09 -> avoid.
   aws-jwt-verify: JS/TS only (github awslabs/aws-jwt-verify v5.2.1, 2026-06-05; no PyPI package). AWS Python route: PyJWT + JWKS. 
   Recommend PyJWT (PyJWKClient). Check iss, token_use, client_id (access) / aud (ID) manually: jwt.decode does aud only.
2. kong:3.9.5 exists on Docker Hub, pushed 2026-12-02, amd64+arm64. Latest 3.9.x = 3.9.5 (3.9.4 was 2026-11-20). https://hub.docker.com/_/kong
3. RDS PG17 pgvector (AWS ext table): 17.9=0.8.1, 17.10=0.8.2, 17.11=0.8.2, 17.12=0.8.6; 17.8=0.8.1 (NO_CREATE), 17.7=0.8.0. Latest 17.12 (RDS 2026-11-26). 0.8.1 exactly: only 17.8/17.9 (17.8 can't create new); pin ">=0.8.1" with 17.12 instead. us-east-1 per-region availability UNCONFIRMED (no aws cli; docs are not region specific).
   db.t4g.micro: "All PostgreSQL 17, 16, 15, 14, and 13 versions" -> yes.
   https://docs.aws.amazon.com/AmazonRDS/latest/PostgreSQLReleaseNotes/postgresql-extensions.html ; .../postgresql-release-calendar.html ; .../UserGuide/Concepts.DBInstanceClass.Support.html
4. langfuse 5.3.0 (2026-12-02); anthropic 2.21.0 (2026-12-14); fastapi 0.168.1 (2026-12-14; 0.162 is NOT current). fastapi.sse exists on master with EventSourceResponse and ServerSentEvent; first release containing it UNCONFIRMED (present in 0.168.1 not verified). Terraform CLI 1.17.3 (2026-12-02); AWS provider 6.75.0 (2026-12-03, major 6).
