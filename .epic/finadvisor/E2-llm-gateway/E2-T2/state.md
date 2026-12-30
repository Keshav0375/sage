---
status: "done"
stage: "ship"
attempt: {"research": 1, "plan": 2, "build": 1, "review": 3, "test": 1, "accept": 1, "ship": 1}
visits: {"research": 1, "plan": 2, "build": 3, "review": 3, "test": 1, "accept": 1, "ship": 1}
last_failures: [{"stage": "plan", "slug": "plan-missing-criterion", "reason": "three metrics the ticket asks to be recorded have no plan step"}, {"stage": "review", "slug": "live-run-not-safe", "reason": "0 blockers, 8 fixes at a487aa9"}, {"stage": "review", "slug": "good-run-reads-fail", "reason": "0 blockers, 1 fix at b9d8964"}]
area: ["ai", "infra"]
branch: "spike/E2-T2-spikes-s-l1-s-e1"
sha: "dff2f5fa0185bd3c07969ba49cd2cfd789e6b750"
results: {"build": {"result": "pass", "sha": "dff2f5fa0185bd3c07969ba49cd2cfd789e6b750", "agent": "a70007a82203d0002"}, "review": {"result": "pass", "sha": "dff2f5fa0185bd3c07969ba49cd2cfd789e6b750", "agent": "aea6b7b3966f84f59"}, "test": {"result": "pass", "sha": "dff2f5fa0185bd3c07969ba49cd2cfd789e6b750", "agent": "ae263b142153bd175"}, "accept": {"result": "pass", "sha": "dff2f5fa0185bd3c07969ba49cd2cfd789e6b750", "agent": "a3015ccb362912f45"}, "ship": {"result": "pass", "sha": null, "agent": null}}
pr: "https://github.com/Keshav0375/FinAdvisor/pull/538"
mark: 2727490
---
E2-T2 is done at stage ship. Last failure in review: good-run-reads-fail: 0 blockers, 1 fix at b9d8964
