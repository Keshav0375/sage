# VALKEY_URL: refuse a query string, a fragment and an unencoded password

- Type: bug. Epic: E8, by E8-T12 (ElastiCache, the first URL that holds credentials). Human only: no.
- Why: a query string in the URL overrides the client's arguments, so it can remove the 50 ms limit or turn the TLS checks off. Credentials that are not percent-encoded and start with digits can show in part in the boot traceback. Only the operator sets the value.
- What to do: in `_valkey_url_safe` (`backend/src/config.py:259`) refuse a URL with a query, a fragment, or an at sign in its path; extend `test_valkey_url`.
- Evidence: `E2-T10/review.md`.
