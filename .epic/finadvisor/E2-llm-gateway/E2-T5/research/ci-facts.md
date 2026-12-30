# E2-T5 ci-facts
## (1a) git -C .../worktrees/E2-T5 log --oneline -8
b906a23 [Fin-E2T02] Spikes S-L1 and S-E1: answer, embed and rerank through Kong (#538)
7df6ab9 [Fin-E2T04] Add the coverage gate and E9 to the epic order (#537)
38894fe [Fin-E2T10] Add Valkey to compose and CI, and move the answer cache to it (#536)
71110ce [Fin-E2T01] Spike S-K1: Kong 3.9.5 model egress without a licence (#535)
122d042 [Fin-E2T03] Split CI into backend, security and compose workflows with gates (#534)
dbd5246 [Fin-E0T13] Keep one ticket in progress and start the next one (#477)
2f68949 [Fin-E1T10] Prove rollback without downtime, keep verifiers out of migrate logs (#472)
64156f7 [Fin-E1T10] Add embedding generations with active-pointer switch and rollback (#471)
## (1b) git -C ... status --short
(empty output, worktree clean)
## (2a) command -v trivy
(no output, exit 1: no trivy binary on PATH)
## (2b) docker image ls --digests (filtered kong|trivy)
kong                                   3.9.5   sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683   f39e2df1b00f   2 weeks ago   552MB
aquasec/trivy                          0.77.0  sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36   6c905f47039c   4 weeks ago   261MB
kong                                   3.9.4   sha256:0bf9f0968cbe341a97dccbfe43529bd1e276b5b911cc75015370f1d4b4a256fb   0bf9f0968cbe   5 weeks ago   552MB
## (2c) trivy scan (run via local aquasec/trivy:0.77.0 image, since no binary; both kong:3.9.5 and aquasec/trivy were local)
Command: docker run --rm -v /var/run/docker.sock:/var/run/docker.sock aquasec/trivy:0.77.0 image --severity HIGH,CRITICAL --ignore-unfixed --quiet kong@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683
Total: 2 (HIGH: 2, CRITICAL: 0)
Target kong@sha256:f39e... (ubuntu 24.04): 2 vulnerabilities
CVE-2026-150246  library login/passwd  HIGH  status fixed  installed 1:4.13+dfsg1-4ubuntu3.2  fixed 1:4.13+dfsg1-4ubuntu3.4  shadow-utils LPE via AccountsService and shadow-utils prefix symlink race
## (3) docker buildx imagetools inspect kong:3.9.5@sha256:f39e2df1...
MediaType: application/vnd.oci.image.index.v1+json (multi-arch index)
Manifests: linux/amd64 (sha256:53b30021...), linux/arm64/v8 (sha256:dbabf057...), plus attestation manifests (unknown/unknown)
Result: YES, the index includes linux/arm64 (linux/arm64/v8, org.opencontainers.image.version 3.9.5-ubuntu).
## (4a) gh api repos/Keshav0375/FinAdvisor/branches/master/protection/required_status_checks
strict: false
contexts: compose, ticket-title, backend-static, backend-unit, backend-integration, pip-audit, gitleaks, trivy
## (4b) gh api repos/Keshav0375/FinAdvisor/branches/main/protection/required_status_checks
{"message":"Branch not protected","status":"404"} (HTTP 404)
## Not found
- trivy binary: not on PATH (command -v). Used the local aquasec/trivy image instead.
- No paid call, no image pull, no install, no clone or worktree change were made.
