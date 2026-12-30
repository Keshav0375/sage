# E2-T4 What does epic_flow.py write to Project #7 today and after this ticket, and is it safe?

Paths without a prefix are in the worktree `context/.runtime/sde/worktrees/E2-T4`. Board facts are from 2026-12-30.

## Answer
It is safe. Against the board as read on 2026-12-30, the first run on the PR makes **3 item-field writes** (#514 Ready -> In progress, #374 In progress -> Ready, `Ticket type`=Story on #377) plus the usual view-filter rewrite. The two Status moves happen today too; the only new write is #377. Adding 525 to `ORDER` itself writes nothing. This is about 8 `gh` calls, roughly 10 s (ESTIMATE), well inside 5 minutes. No KeyError: #525 is on the board.

## Evidence

### Board (read-only, 2026-12-30)
Full output: `research/epic-flow-board-raw.md` and `research/epic-flow-main-raw.md`.
`gh api graphql` was NOT run: `factory/sde/hooks/guard.py` rejects `gh api` with `-f/-F` and no GET. Used REST GET, `gh project`, `gh issue view` and the public project page instead.

| Fact | Value | Command |
|---|---|---|
| #525 | open, "[E9] End-to-end demo", label `epic`, no parent, item `PVTI_lAHOBTMg2M4BqpYOzhVtnhc` of project #7, Status Ready, no Ticket type | `gh api repos/Keshav0375/FinAdvisor/issues/525`; `gh issue view 525 -R Keshav0375/FinAdvisor --json projectItems`; `gh project item-list 7 --owner Keshav0375 --format json -L 1000` |
| `Ticket type` | exists, single select, options exactly `Spike`, `Story`, `Bug` | `gh project field-list 7 --owner Keshav0375 --format json -L 100` |
| Items | 161, all FinAdvisor issues: 10 epics (ORDER + 525) and 151 tickets (120 open, 31 closed) | `gh project item-list` joined with `gh api "repos/Keshav0375/FinAdvisor/issues?state=all&per_page=100" --paginate` |
| Neither ticket nor epic | none: 0 tickets without parent, 0 nested, 0 from another repo, 0 empty Status | same |

Tickets by label (no ticket has two type labels):

| label | open | closed | empty `Ticket type` |
|---|---|---|---|
| story | 115 | 26 | 0 |
| spike | 5 | 4 | 0 |
| bug | 0 | 0 | 0 |
| none | 0 | 1 | 1 (#377, "[Removed] ...", label `ticket` only, under #355) |

Set values: Story 141, Spike 9, Bug 0; none disagrees with its label.

Sub-issue order: active epic is #355 (#1 16/16 and #356 11/11 closed, #355 4/18). Its spikes come first (#473 closed, #374 open), then stories. #525 has 11 open stories and no spike. (`gh api "repos/Keshav0375/FinAdvisor/issues/<n>/sub_issues?per_page=100"`)

Status now: #355 and #374 In progress, #514 Ready. No open PRs (`gh pr list --state open` -> `[]`).

### main() on a pull_request event (`.github/scripts/epic_flow.py`)
Triggers: `.github/workflows/epic-flow.yml:7-10`, PRs into `master`, types opened, reopened, edited, closed (not synchronize, so later pushes do not rerun it).

1. `:95`, `load()` `:34-46`: reads only. A failed query calls `sys.exit` (`:29-30`) before any write.
2. `:109-111`: items with no Status get Ready, or Closed if the issue is closed. Today: 0 writes.
3. `:119-124` with `pr_targets` `:54-69`: targets are `close/fix/resolve/ref #N` in title or body plus the `Fin-ExTyy` key in the title. Opened, reopened, edited -> In progress. Closed and merged -> Dev complete. Closed unmerged -> none (`:64-65`), but the rest of main still runs. A ticket never moves backwards (`:121`). `started` is set only for a move to In progress (`:123-124`).
4. `:131-138`: done epics -> Closed; the first not-done epic -> In progress; any later epic that is In progress -> Ready.
5. `:141-144`: reads the active epic's sub-issues.
6. `:145-147` with `ticket_moves` `:72-88`: closed tickets In progress -> Closed; exactly one ticket stays In progress (`started` wins, the others -> Ready); if none, the first Ready ticket of the queue starts.
7. `:149-152`: rewrites the "Ticket board" filter on every run, even when unchanged.

The factory's PR body is `Refs #{issue}` (`factory/sde/templates/pr_body.md:3`) and the title carries the key, so the target is #514.

| event | writes (from today's board) |
|---|---|
| opened | #514 -> In progress (`:122`); #374 -> Ready (`:147`, `started=514`); #377 Ticket type=Story (new); view filter |
| edited | none if #514 is already In progress; view filter |
| closed, merged | #514 -> Dev complete; #374 -> In progress (first Ready in the queue); view filter |
| closed, unmerged | no PR move; view filter |

`pr-ticket.yml:38` turns on auto-merge, with a PAT so the merge triggers epic-flow (`:35`).

### What 525 in ORDER changes
- Today #525 is a ticket (`:145`, `n not in ORDER`): open, Ready, not in the #355 queue, so it never starts. After: an epic. `epic_done(525)` is False and #355 is active, so `:137` finds Ready and writes nothing.
- If #525 were not on the board: `status[epic]` at `:137` raises KeyError on the first run (an earlier epic is active). `by_num[num]` at `:105` raises it when #525 is done or becomes active. Neither applies.

### Time (ESTIMATE)
Calls in the first run: 1 meta + 2 item pages (161 items) + 1 sub-issues + 3 field writes + 1 view = 8.
Measured: step "Move the active epic" 5 s in run 52745146870 (`gh run view 52745146870 -R Keshav0375/FinAdvisor --json jobs`); one REST page of 100 items 1.05-1.13 s. So about 1 s per call, about 10 s in total. Last 10 runs took 14-44 s end to end, all successful. The GraphQL query itself was not timed.
A run that had to fill all 151 types would take about 150-300 s and could hit the limit. It does not apply (1 empty), and a rerun would continue where it stopped.

### Which copy runs
`issues` events run on `main` (run list, branch column). `origin/main`'s `epic_flow.py` is identical to master today, with the same 9-entry ORDER (`git show origin/main:.github/scripts/epic_flow.py`, blob SHA matches GitHub). Merging this ticket into `master` does not change that copy.

## For the plan

### Smallest change (`.github/scripts/epic_flow.py`)
1. `:19-20`: `ORDER = [..., 360, 525]  # E0 to E9`. Add one docstring line (`:1-10`) on Ticket type.
2. `load()` meta query (`:35-36`): add
   `types: field(name:"Ticket type"){... on ProjectV2SingleSelectField{id options{id name}}}`
3. `load()` items query (`:39-40`): inside `... on Issue{}` add `labels(first:20){nodes{name}}`; beside the Status value add
   `type: fieldValueByName(name:"Ticket type"){... on ProjectV2ItemFieldSingleSelectValue{name}}`
4. Pure function:
```python
def ticket_type(num, labels, current):
    """`Ticket type` to write, or None: epics get none and a set value stays."""
    if num in ORDER or current:
        return None
    return next((t for t in ("Spike", "Bug", "Story") if t.lower() in labels), "Story")
```
5. A loop at the **end** of `main()`, after the view update:
```python
    types = meta.get("types") or {}
    ids = {o["name"]: o["id"] for o in types.get("options", [])}
    for num, item in by_num.items():
        want = ticket_type(num, {l["name"] for l in item["content"]["labels"]["nodes"]}, (item["type"] or {}).get("name"))
        if not want:
            continue
        if want not in ids:
            print(f"#{num}: no Ticket type option {want}, skipped")
            continue
        # same updateProjectV2ItemFieldValue mutation as set_status, with types["id"] and ids[want]
```
   Factor the mutation at `:104-105` into one small helper used by both.

**How a set value stays:** the function returns None for any non-empty `current`, also one that disagrees with the label, so no mutation is sent. An unset value reads as null, the same as Status (`:99`, `:110`).

**Epic or ticket:** `num in ORDER`, the rule already at `:145`. One source, and it matches the board (the 10 `epic`-labelled items are exactly ORDER + 525). Do not add a second rule based on labels or parents.

**Tests** (`tests/ci/test_epic_flow.py`, no network; it loads the script at `:7-12`):
- `test_order_ends_with_e9`: `len(ORDER) == 10` and `ORDER[-1] == 525`.
- `test_ticket_type_from_label`: `ticket_type(999, {"spike"}, None) == "Spike"`, same for bug and story; `{"ticket"}` -> "Story"; `ticket_type(999, {"spike"}, "Story") is None`; `ticket_type(525, {"epic"}, None) is None`; `ticket_type(355, set(), None) is None`.

### Traps
- The PR title and body must not contain `Refs #525` or `Closes #525`. Today that would make #525 `started`, push #374 to Ready and leave #525 In progress. After the change it is set In progress and then back to Ready, with two stray writes and `started` still affecting nothing useful. `E9 (#525)` does not match `ISSUE_REF` (`:49`).
- Opening this PR moves #374 (E2-T2) back to Ready while #514 is in progress. This is existing behaviour; it returns on merge if #374 is still the first Ready ticket.
- #377 (closed, removed) will get Story. That follows the ticket ("no such label: Story"). Do not add a closed-issue exception.

### Other places that know ORDER, epic numbers or Ticket type
Grep of the worktree for `epic_flow|epic-flow|ORDER|360|E0 to E8|Ticket type` (the other `ORDER` hits are SQL):
- `.github/scripts/epic_flow.py:3,5` (docstring), `:19-20` (list and comment), `:131`, `:145`
- `.github/workflows/epic-flow.yml:3,14,30`: name and run line only, no change
- `.github/workflows/pr-ticket.yml:5,35`: comments only, no change
- `docs/repo-layout.md:21`: describes the script; optionally add "sets Ticket type". No epic numbers there
- `tests/ci/test_epic_flow.py:1,7-13`
- No `Ticket type` hit in the worktree. `context/finadvisor/arch/deep-dive/14-delivery-workflows.md:46` and `16-everything-as-code.md:41` only name the workflow

## Decisions
- **Missing field or option:** print and skip that type write, never `sys.exit`; do the type loop last. Reason: Status moves are the board flow and must not stop because of a cosmetic field; a mutation that fails in the loop then exits after the moves are done. Today the script does not know the field, so none of this matters today.
- **Two type labels:** Spike, then Bug, then Story. Deterministic, and spike matches the spikes-first rule. No such ticket exists today.
- **Closed tickets** are filled too (1 write).
- **Follow-up, not in this ticket:** `main` keeps the old script for `issues` events. Once #360 closes, the old copy treats #525 as a ticket and can fight the master copy over its Status (inferred from `:145` and `:72-88`). `main` needs the new script before E9 starts.
- The PR-branch token exposure is already recorded in `follow-ups/E2-T3-ci-hardening.md`.

## Unverified
- The new GraphQL fields (`labels`, aliased `field` and `fieldValueByName`) were not run. The first PR run proves them; a bad query exits before any write (`:29-30`).
- Whether `field(name:)` for a missing field returns null or a GraphQL error was not checked. If it errors, the whole run stops in `load()`, so the skip covers a missing option for certain, and a missing field only if the result is null. The field exists today.
- GraphQL-side view list, archived items and GraphQL timing: not checked.
- Board state can move before the PR opens (E2-T2 is active).
