# replan-e7 plan (attempt 2, rounds 1 and 2)
| step | worker | output | state |
|---|---|---|---|
| w1 | a21207e0cc7e1ef9a: T4, T5, T23, E2-T2 line, epic.md | moves-e7b-w1.md (12) | done |
| w2 | a80dc5d2a91d219de: T12, T13 | moves-e7b-w2.md (4) | done |
| w3 | a23e2a6f430b84002: T18, T20, T21 | moves-e7b-w3.md (9) | done |
| w4 | a1d5b2c3ce300f271: E2-T2, E2-T3, E3-T1, E5-T1, E8-T18 | - | done |
| chk | coordinator (grep/read) | - | done |
| merge | w3 | moves-e7b.md (25) | done |

Split: T13 makes env-up, _preflight, _build, infra, _migrate-seed, index, first deploy-backend, first deploy-frontend, first _smoke. T20 makes _deploy, deploy-demo and moves both deploy files onto _deploy. T21 owns the body of _smoke.
