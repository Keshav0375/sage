---
status: "done"
stage: "ship"
attempt: {"research": 1, "plan": 2, "build": 1, "review": 3, "test": 1, "accept": 1, "ship": 1}
visits: {"research": 1, "plan": 2, "build": 3, "review": 3, "test": 1, "accept": 1, "ship": 1}
last_failures: [{"stage": "plan", "slug": "plan-missing-criterion", "reason": "run.sh as planned can exit 0 when it could not run its checks (criterion 1)"}, {"stage": "review", "slug": "schema-key-order-lost", "reason": "row 2 prints PASS, but Kong's chat route reorders the response_format schema keys, and the order changes per call"}, {"stage": "review", "slug": "preserve-unbuffered-condition-missing", "reason": "the fallback table says the (b) preserve chat route streams unbuffered, but that holds only while Kong can read the request body"}]
area: ["infra", "ai"]
branch: "spike/E2-T1-spike-s-k1-kong-model-egress"
sha: "4bf860d41a2120b97b4583ead51e6a457c9156e2"
results: {"build": {"result": "pass", "sha": "4bf860d41a2120b97b4583ead51e6a457c9156e2", "agent": "aa67695a5c1238546"}, "review": {"result": "pass", "sha": "4bf860d41a2120b97b4583ead51e6a457c9156e2", "agent": "a2b2e77f869315c15"}, "test": {"result": "pass", "sha": "4bf860d41a2120b97b4583ead51e6a457c9156e2", "agent": "a4b79ad36d63e1dd4"}, "accept": {"result": "pass", "sha": "4bf860d41a2120b97b4583ead51e6a457c9156e2", "agent": "a5f44600004fc6ca4"}, "ship": {"result": "pass", "sha": null, "agent": null}}
pr: "https://github.com/Keshav0375/FinAdvisor/pull/535"
mark: 1652714
---
E2-T1 is done at stage ship. Last failure in review: preserve-unbuffered-condition-missing: the fallback table says the (b) preserve chat route streams unbuffered, but that holds only while Kong can read the request body
