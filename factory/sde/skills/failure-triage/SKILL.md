---
name: failure-triage
description: "What to do when a stage of an SDE ticket fails: read the report, find the real cause, give the failure a stable slug and write the previous line for the next attempt."
---

# Failure triage

A retry with the same prompt gives the same failure. Before the next brief, read the report file (not
only the reply) and say what was wrong in one sentence.

## What the engine does

research fails: research again. plan fails: plan. build, review, test, ui_test, accept, ship fail:
back to build. A slug that starts with `env-` repeats the same stage and does not go to build. The same slug 3 times in a row: back to research. A stage that
fails 10 times: the ticket is blocked.

## Cause, then action

| Signal | Cause | Put in the next brief |
|---|---|---|
| test red, the code is wrong | code | editor: test name, assertion, file:line suspected |
| test asserts something the ticket or arch does not say | test | test-writer: the sentence that rules |
| ImportError, missing fixture, missing env key | wiring | editor: the file the plan missed (conftest `TEST_ENV`, compose env, `.env.integration`) |
| a criterion has no place in the plan; a caller nobody listed | plan | edit-planner: the criterion or grep result |
| a library or Kong behaves unlike research says | research | researcher: the observed output against the claim |
| `tests/ci` or `test_service_gate.py` red | a pinned list | editor: update the pin in the same commit |
| port in use, docker not running, network, disk full, image pull failed | environment | slug `env-<thing>`: the same stage runs again; twice: follow-up, then `engine.py block` |
| passes alone, fails in the suite, or passes on rerun | flaky or order | editor: make it deterministic; never add a retry or a skip |
| the same test red on origin/master | not this ticket | editor fixes it if small and needed for CI; else a follow-up, then `engine.py block` |
| needs a real key, AWS or a human | cannot be done here | stub path per the ticket; mark "after merge", follow-up |
| ticket contradicts the arch | stale ticket | the arch wins; record the decision; pass it to planner and editor |

A failure no loop can fix (a repo setting or secret, auto-merge off, master red):

```
python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/engine.py block E2 <KEY> --reason "<why>"
```

## Slug

`<kind>-<thing>`, kebab case, at most 40 characters: `test-leak-matrix`, `lint-mypy`,
`review-rls-bypass`, `ci-compose`, `conflict`, `research-kong-sse`, `env-docker`.

- The same thing failing again gets the SAME slug, so 3 repeats send it to research. Read the last
  failures in the ticket's `state.md` before you name a new one.
- A different defect gets a different slug. Do not reuse or vary a slug to steer the engine.

## The previous line

```
previous: test-answer-cache-ttl: expected TTL 86400, got -1; SET is missing EX in cache/answer_cache.py
```

Name the check, the observed value and what to change. Add the report path under `inputs:`.

## When it is not moving (loop 5 or more)

- Compare the last reports: the same file going back and forth means two checks disagree. Decide
  which the arch supports and write it in `.epic/finadvisor/<epic folder>/decision.md`; give both agents that line.
- Ask for a smaller step: the editor fixes only the named failure and proves it.
- Do not weaken a test, a gate, a lint rule or a coverage limit to get through. A blocked ticket
  with a clear reason is a good result; a green one that hides a defect is not.
