# Refuse a query, fragment, whitespace and a bad port in KONG_LLM_BASE_URL

- type: bug, epic: E2, human only: no. From E2-T6/review.md (security note).
- Why: `http://kong/llm\n` or `http://kong:abc/llm` boots, then every call raises `httpx.InvalidURL`; a `#f` drops the role from the
  path. An operator mistake only: no value reaches a host outside the rule.
- What to do: reject them in the shared check in `backend/src/config.py` (`_http_url`) with one test per case.
