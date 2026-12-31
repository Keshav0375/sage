---
status: "running"
stage: "review"
attempt: {"research": 1, "plan": 2, "build": 1, "review": 2}
visits: {"research": 1, "plan": 2, "build": 2, "review": 2}
last_failures: [{"stage": "plan", "slug": "plan-missing-criterion", "reason": "the named test for \"probe success closes the breaker\" passes on code that never closes it."}, {"stage": "review", "slug": "late-reply-shortens-shed-level", "reason": "4 fix findings and no blocker at sha 3155e8a"}]
area: ["ai", "backend"]
branch: "feat/E2-T12-breaker-tier-degrade-concurrency"
sha: "47cabb823839bbb10336c06d9a874ccfeaadd6af"
results: {"build": {"result": "pass", "sha": "47cabb823839bbb10336c06d9a874ccfeaadd6af", "agent": "a84e7f041063599f1"}}
pr: null
mark: 10444008
---
E2-T12 is running at stage review. Last failure in review: late-reply-shortens-shed-level: 4 fix findings and no blocker at sha 3155e8a
