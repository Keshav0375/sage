# Prove rediss:// and RBAC against a real ElastiCache

- Type: story (part of E8-T12, no new ticket). Epic: E8. Human only: needs an AWS account.
- Why: E2-T10 tested the TLS options of `build_valkey` only by reading the client's arguments. No TLS server was used.
- What to do: in E8-T12, connect with a `rediss://` URL and RBAC user, and check that a wrong host name is refused. Scan the pinned Valkey image for vulnerabilities before E7-T11 deploys it.
- Evidence: `E2-T10/acceptance.md`, `E2-T10/review.md`.
