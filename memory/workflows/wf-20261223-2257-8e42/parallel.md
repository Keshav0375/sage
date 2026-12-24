# Parallel mode (Keshav, 2026-12-24: "swarm more agents, as fast as possible"). Wins over rules.md where they differ.

- Each ticket has its own git worktree and branch, already created: /Users/keshav/Projects/FinAdvisor/.worktrees/<ticket>. Work ONLY there. Never check out, stash, commit or clean in the main clone /Users/keshav/Projects/FinAdvisor or in another worktree. Do not use brancher mode=start; set the ticket to In progress with a comment on the issue.
- Install the Python environment for the worktree itself (poetry in <worktree>/backend). Do not use the main clone's .venv.
- Integration tests: `make test-integration ENV_FILE=/Users/keshav/Projects/sage/memory/workflows/wf-20261223-2257-8e42/env/<ticket>.env INTEGRATION_PROJECT=fa-<ticket in lower case>` from the worktree root. Own ports, own compose project. If a variable cannot be overridden this way, pass it in the environment. If a new required key is in .env.integration, copy it to that env file. Stop your own stack after each run.
- Shared contract: copy /Users/keshav/Projects/sage/memory/workflows/wf-20261223-2257-8e42/interfaces.py BYTE FOR BYTE to backend/src/retrieval/interfaces.py (and an empty backend/src/retrieval/__init__.py) in each ticket that needs it. Nobody changes it; ask the boss. Equal copies on two branches merge without a conflict.
- Settings keys, .env.example lines and ADDED_INTEGRATION entries (tests/test_service_gate.py): put your lines beside a DIFFERENT existing line than the end of the list, to prevent merge conflicts: T5 after test_kafka_reachable, T6 after test_race_harness, T9 after test_v3_schema, T10 after test_leak_matrix, T11 after test_rls_roles. In Settings, one block per ticket next to the related block.
- Before the checkers start: `git fetch` and rebase the unpushed branch on origin/master (allowed, because it is not pushed), then run the full suite. Master does not demand an up-to-date branch: after the checks, rebase again only if GitHub reports a conflict. After such a rebase the reports must be fresh again, with a small scope.
- After a push: no rebase and no force push; merge origin/master into the branch instead.
- Up to 4 agents per executor at the same time: run runner, security, warden and code-reviewer together. Do not wait between steps. Fresh agents always.
- Push with `git -C <worktree> push -u origin <branch>`; open the PR with `gh pr create --head <branch>`.
- One executor per ticket, 3 usd hard cap each. The editor gets the full ticket path and the binding decisions; it writes tests first and proves that each fails without its rule.
- Quality does not go down for speed: six fresh reports, a GREEN verifier, green CI.
- Remote branches: one per open PR, deleted on merge.

## Verify turn (added 2026-12-24)
- The plugin starts builder:verifier only when the MAIN clone /Users/keshav/Projects/FinAdvisor is on the ticket's branch. So the main clone is used by one ticket at a time, for verifier and ship only. The boss gives the turn and does the switch.
- When your six reports are fresh and pass: hand back `READY <ticket> <full sha>`, nothing more. The boss answers with `TURN <ticket>`.
- In your turn: verifier in the main clone, then push from the main clone and open the PR. Hand back at once with `SHIPPED <PR>`; the turn ends there. Wait for CI after that.
- A RED verdict or a fix ends the turn too: edit again only in your worktree, after the boss gives the branch back.
- The plugin may still allow only 3 agents at once per executor: then start the fourth when one ends.

## Places for new lines (prevents conflicts in .env.example, config.py, docker-compose.yml)
- T8: before the Cognito block; compose after LLM_MODEL_AUX. T5: before "# Langfuse". T6: before "# HTTP server"; compose after READINESS_CACHE_TTL_S. T9: after READINESS_CACHE_TTL_S; compose after PII_MODE. T11: after the HTTP server block; compose after DB_CONNECT_TIMEOUT_S. T7: rerank keys inside the T8 gate block, after RERANK_MODEL. T10: no new keys if possible.
- Before READY: test the merge with origin/master with `git merge-tree --write-tree HEAD origin/master`.
