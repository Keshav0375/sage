# Any KONG_NGINX_* value can inject a debug error_log

- type: bug, epic: E7 (E7-T8). Human only: no
- from: E2-T15/research.md Decision 14a (measured: 194 debug lines). Debug lines hold the OpenAI key.

Why: Kong pastes a `KONG_NGINX_*` value into nginx.conf, so `...; error_log /dev/stderr debug` in any of them switches debug on.
It needs write access to the env of the kong service. E2-T15 refuses only the names that end in `ERROR_LOG` and `KONG_LOG_LEVEL_FILE`.
Do: in E7-T8 allow only a fixed list of `KONG_*` names in the AWS task definition, with a test.
