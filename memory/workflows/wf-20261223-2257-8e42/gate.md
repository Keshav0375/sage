# E1-T8 gate: landing record

- PR: https://github.com/Keshav0375/FinAdvisor/pull/465, merged (squash) as b56bf16c6ec2ac5db5a1edb7ec59802c4084c56d
- Verifier a9f1acaa79fbfe72b: GREEN at head 3e1dc4d010d3242a0757ebe29816ed72c578acc5
- Tests: unit 468, integration 75, tests/ci 45, changed-line coverage 96.3%
- CI: all checks green (flow, ticket-title, backend-static, backend-unit, backend-integration, compose, gitleaks, pip-audit, trivy)
- Criteria (issue #409): 1 met, 2 met, 3 OPEN (needs real golden set E5-T3), 4 met, 5 met
- Demo thresholds (backend/src/retrieval/gate_thresholds.json): GATE_SCORE_MIN 0.68, GATE_GAP_MIN 0.38, precision 1.0, demo_set true
- fitted_on: sha256:986ff7e97c4a4d5e8c19bce2e7de60a99cbb48fb06383bb36ffbcaafcc3cd867
- Issue #409: left OPEN, comment posted
- Board: no "Dev complete" value exists (board_set.py maps todo, in_progress, review, done, blocked); not moved
- Ticket E1-T8: status stays "review"; pr link already set
- Open points:
  - no floor on refusals in --check
  - E5-T3 adapter for fit_gate.py still needed
  - E2-T4 maps LOW_CONFIDENCE to NO_FIRM_DOCUMENTATION
  - a reranker that scores only some passages is refused on every query (E1-T7)
- Not run locally: trivy, bandit, semgrep, live Retriever fit
