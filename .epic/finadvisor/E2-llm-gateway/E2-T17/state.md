---
status: "done"
stage: "ship"
attempt: {"research": 1, "plan": 1, "build": 1, "review": 2, "test": 1, "accept": 1, "ship": 1}
visits: {"research": 1, "plan": 1, "build": 2, "review": 2, "test": 1, "accept": 1, "ship": 1}
last_failures: [{"stage": "review", "slug": "no-store-missing", "reason": "the 6 new personal-data routes send no Cache-Control: no-store, which arch 17.10 requires from the api"}]
area: ["backend", "database"]
branch: "feat/E2-T17-conversation-and-feedback-routes"
sha: "ec04a01b138c597d6c45a56a48b73b9213804267"
results: {"build": {"result": "pass", "sha": "ec04a01b138c597d6c45a56a48b73b9213804267", "agent": "a803ca299b90898d9"}, "review": {"result": "pass", "sha": "ec04a01b138c597d6c45a56a48b73b9213804267", "agent": "aa8623fd09a427d17"}, "test": {"result": "pass", "sha": "ec04a01b138c597d6c45a56a48b73b9213804267", "agent": "a5303c51eaf28b415"}, "accept": {"result": "pass", "sha": "ec04a01b138c597d6c45a56a48b73b9213804267", "agent": "a443c63a8fef3b919"}, "ship": {"result": "pass", "sha": null, "agent": null}}
pr: "https://github.com/Keshav0375/FinAdvisor/pull/549"
mark: 9057947
---
E2-T17 is done at stage ship. Last failure in review: no-store-missing: the 6 new personal-data routes send no Cache-Control: no-store, which arch 17.10 requires from the api
