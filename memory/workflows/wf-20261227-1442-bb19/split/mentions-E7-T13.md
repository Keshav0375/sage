# Mentions of E7-T13 after the split (first = E7-T13, second = E7-T13b)

| file | line text | should point to |
|---|---|---|
| E7-T9 (l.30) | E7-T13 adds `jobs seed` with the E4-T10 seed | first |
| E7-T9 (l.31) | E7-T13 passes `run --source <id>` as the command override | first |
| E7-T9 (l.56) | the workflows that run the jobs (E7-T13) | first |
| E4-T10 (l.21) | E7-T13 runs this command in `index.yml`, after `seed` | first |
| E7-T11 (l.24) | app client id output of `edge`; `deploy-backend.yml` passes it | second |
| E7-T12 (l.24) | `Cache-Control` of each S3 object: the upload sets it, E7-T13 | second |
| E7-T12 (l.44) | Cognito domain (read by `deploy-frontend.yml`) | second |
| E7-T12 (l.46) | The SPA build and upload (E3, E7-T13) | both (build first, upload second) |
| E7-T14 (l.8) | depends_on: ["E7-T13"] | second (`write-manifest` job of `env-up.yml`; first comes through it) |
| E7-T14 (l.22, 23, 26) | `write-manifest` (E7-T13); extend `jobs seed` (E7-T13); `env-up` workflows and base `jobs seed` | `write-manifest` and env-up: second; `jobs seed`: first |
| E7-T15 (l.8, 31) | depends_on E7-T13; `40-migrate-seed.yml` (E7-T13) | first (the text also uses the old file name; new name `_migrate-seed.yml`) |
| E7-T16 (l.8, 33) | depends_on E7-T13; add a last job to `env-up.yml` (E7-T13) | second |
| E7-T16 (l.31, 57) | registry entry without `"migrated": true` | first sets it, second creates the entry |
| E7-T18 (l.8, 22, 30) | depends_on E7-T13; `deploy-backend.yml` (E7-T13); `env-up` (E7-T13) input `eval_suite` | second |
| E7-T20 (l.8, 31, 37) | depends_on E7-T13; add step to `_migrate-seed.yml`; move `deploy-backend` / `deploy-frontend` | second in depends_on; `_migrate-seed.yml` and `_build.yml`: first |
| E7-T21 (l.8, 19, 22) | E7-T13 ships `_smoke.yml`; first version: E7-T13 | second |
| E7-T23 (l.8, 29) | depends_on E7-T13; `index.yml` (made by E7-T13) | first |
| E8-T6 (l.24, 25) | the import step is in E7-T13; extend the `10-preflight` checks of E7-T13 | first (`10-preflight` is now `_preflight.yml`) |
| E8-T10 (l.22) | `prod_account_id: null` in `infra/accounts.json` (E7-T13) | first |
| E9-T2 (l.8) | depends_on includes E7-T13 | both |
| E9-T2 (l.21) | `.github/workflows/80-smoke.yml` (E7-T13) | second (now `_smoke.yml`) |
| E7 epic.md (l.30) | E7-T13 `env-up` and the workflows it calls | both (two lines) |
| E7 epic.md (l.50, 56-58, 78) | `env-up.yml`, `deploy-backend.yml`, `deploy-frontend.yml`, `_smoke.yml`, `env-up` order and `env-report.json` | second |
| E7 epic.md (l.51-55) | `_preflight.yml`, `_build.yml`, `infra.yml`, `_migrate-seed.yml`, `index.yml` | first |
| plan.md (l.197) | E7-T13 row: env-up workflows ... | both (two rows: new titles, sizes M and M, depends) |
| plan.md (l.198, 200, 202, 204, 205) | E7-T14, T16, T18, T20, T21 depend on E7-T13 | second |
| plan.md (l.199, 207) | E7-T15, T23 depend on E7-T13 | first |
| plan.md (l.242) | E9-T2 depends on E7-T13 | both |
| README.md | no mention | - |
