verdict: PASS
sha: 43ecc1eec2e94cd3f3938e615d611ad45cb63399

Can epic_flow.py harm the live Project #7? No harm found. On the board as read on 2026-12-30, with PR opened for #514, it records 4 writes:
1. #514 Status Ready -> In progress
2. #374 Status In progress -> Ready (existing one-ticket-in-progress rule, not new in this diff)
3. "Ticket board" view filter `level:Task parent-issue:"Keshav0375/FinAdvisor#355"` (existing, written on every run)
4. #377 Ticket type -> Story (the only write the new code adds; closed, label `ticket`)

## Findings (no blocker, no fix)
- note .github/scripts/epic_flow.py:97 - an epic on the board that is not in ORDER (a future E10) gets `Story`, and it is never corrected (stub: extra item 999 was typed; none on the board today) - ticket part 3 "on tickets, not on epics" - `if num in ORDER or "epic" in labels or current`
- note .github/scripts/epic_flow.py:174 - a value a person sets between load() and the mutation (seconds) is overwritten, only on an item that was empty at load - "a set value stays" - none needed (the mutation has no compare-and-set)
- note .github/scripts/epic_flow.py:152 - if #525 is removed or archived from the board, `status[epic]` raises KeyError after earlier status writes (stub: 1 write, then KeyError: 525); it is on the board today; the line is old, ORDER now reaches it - robustness - `status.get(epic)` plus a guard in set_status

## GraphQL validation (ran)
Schema: https://docs.github.com/public/fpt/schema.docs.graphql (curl, no token, 76759 lines). graphql-core in a scratchpad venv, exact strings captured from load() and set_option().
- Result: `VALID` for the meta query, the items query and the mutation. The schema was built with `assume_valid=True`, because GitHub's file fails graphql-core's own deprecation-consistency check (Node.id and others). Queries were still validated in full.
- `Issue.labels(after, before, first, last, orderBy): LabelConnection` (line 20868, nullable); `LabelConnection.nodes: [Label]` (nullable list and items); `Label.name: String!`
- `ProjectV2.field(name: String!): ProjectV2FieldConfiguration` (line 41858, nullable); the union includes ProjectV2SingleSelectField
- `ProjectV2Item.fieldValueByName(name: String!): ProjectV2ItemFieldValue` (line 42750, nullable); `ProjectV2ItemFieldSingleSelectValue.name: String`
- `ProjectV2SingleSelectField.options(names: [String!]): [ProjectV2SingleSelectFieldOption!]!` (line 44091, non-null)
- `Issue.parent: Issue` (nullable)
- Node limit: items(first:100) x labels(first:20) = 100 + 2,000 = 2,100 nodes per page, plus views(first:50). The limit is 500,000.

## main() with a stubbed gql (scratchpad copy, gh never called)
Stub built from the earlier read-only dump (items.json, issues.json, s355.json): 161 items, 150 with a set type.
- Set type never overwritten: with every set value changed to disagree with its label, the only type write is item377.
- No epic typed: with all 161 types empty, 151 type writes, 0 on the 10 ORDER epics.

| Case | Result | Writes before the stop |
|---|---|---|
| meta, items page 1 or items page 2 query error | exit | 0 |
| subIssues query error | exit | 1 (#514 status) |
| 1st mutation error | exit | 0 |
| view mutation error | exit | 2 (status) |
| type mutation error | exit | 3 (status, view) |
| meta.field null | TypeError | 0 |
| meta.views null | TypeError | 2 (status) |
| meta.types null, types `{}`, or Story option missing | ok, skipped | 3, no type write |
| content.labels null, or a null label node | TypeError | 3 (status, view), no type write |
| item type null | treated as empty, so written | by design |
| content.parent null everywhere | ok | existing epic logic moves #1 and #355; only if the API returned no parents at all, old behaviour |

- Real gql(): `errors` with rc 0, rc 1 and empty stdout all exit; HTML stdout raises JSONDecodeError. All fail before using the data.
- Type writes come last, so a failure there cannot block ticket or epic moves.

## Checked and fine
- BASE_REF (ci-backend.yml:301-302): passed through env, not interpolated into the script; expansion is quoted; `branches: [main, master]` limits the value; on push it is empty and the diff step is skipped.
- Artifacts: names coverage-unit and coverage-integration match `pattern: coverage-*`; same run only; hidden file and `if-no-files-found: error` set.
- Pins: upload-artifact cf430e03 = tag v7.0.2; download-artifact 9000827c = tag v8.0.2 (`git ls-remote --tags`).
- Permissions: workflow stays `contents: read`; backend-coverage has no secret or env credential; no pull_request_target.
- .coverage content: a file made with coverage 7.17.4 and the same config, over code that read a marker secret from env, holds relative source paths and line data only; 0 marker hits, context is empty.
- epic_flow injection: values go to gh as argv items with `-f` for strings (no shell, no @file read); issue titles and labels only feed regex and set membership.
- gitleaks 8.30.1, `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact`: "2 commits scanned ... no leaks found".
- pip-audit (scratchpad venv, latest version, not CI's pin; 102 name==version lines taken from poetry.lock; `--no-deps --strict`, the two CI ignores): "No known vulnerabilities found, 3 ignored".
- No new path for PROJECT_TOKEN; the known exposure is in follow-ups/E2-T3-ci-hardening.md.
- PR body template is `Refs #<issue>`, commit text "E9 (#525)" does not reach pr_targets (title and body only).

## Not checked
- Live GraphQL calls and a live run -> forbidden; the board may have changed since the 2026-12-30 read.
- PROJECT_TOKEN's real scopes -> cannot be read.
- trivy -> no Dockerfile change.
- `git status --short` in the worktree at the end: empty. Nothing was written to GitHub.
