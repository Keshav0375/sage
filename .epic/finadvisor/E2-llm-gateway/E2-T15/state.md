---
status: "done"
stage: "ship"
attempt: {"research": 1, "plan": 1, "build": 1, "review": 2, "test": 1, "accept": 1, "ship": 1}
visits: {"research": 1, "plan": 1, "build": 2, "review": 3, "test": 1, "accept": 1, "ship": 1}
last_failures: [{"stage": "review", "slug": "closed-port-case-vacuous", "reason": "the unreachable Langfuse case never proves that an export was tried"}]
area: ["infra", "observability", "ai"]
branch: "feat/E2-T15-langfuse-generation-spans"
sha: "f6c317df0ac66a408715e28b76e52e28067548d7"
results: {"review": {"result": "pass", "sha": "f6c317df0ac66a408715e28b76e52e28067548d7", "agent": "a9ea692da86b4fdfc"}, "test": {"result": "pass", "sha": "f6c317df0ac66a408715e28b76e52e28067548d7", "agent": "aeb3ce3a94d8bd024"}, "accept": {"result": "pass", "sha": "f6c317df0ac66a408715e28b76e52e28067548d7", "agent": "aa14516022fc37d0a"}, "ship": {"result": "pass", "sha": null, "agent": null}}
pr: "https://github.com/Keshav0375/FinAdvisor/pull/545"
mark: 6481667
---
E2-T15 is done at stage ship. Last failure in review: closed-port-case-vacuous: the unreachable Langfuse case never proves that an export was tried
