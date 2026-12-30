"""Scratch copy of docker-compose.yml: no host ports, internal network, plus a kong service.

argv: the repo's compose file, the kong build context. Prints the copy.
"""

import re
import sys

with open(sys.argv[1]) as handle:
    text = handle.read()

text, removed = re.subn(r"^    ports:\n(?:      - .*\n)+", "", text, flags=re.M)
assert removed >= 1 and "ports:" not in text

KONG = """  kong:
    build: %s
    environment:
      OPENAI_API_KEY: ${OPENAI_API_KEY:?set OPENAI_API_KEY in .env}
      KONG_LLM_API_KEY: ${KONG_LLM_API_KEY:?set KONG_LLM_API_KEY in .env}
      KONG_LLM_API_KEY_NEXT:
      KONG_OFFLINE_ROUTE_ENABLED: ${KONG_OFFLINE_ROUTE_ENABLED:-false}
      OPENAI_UPSTREAM_URL: ${OPENAI_UPSTREAM_URL:-}
      KONG_LLM_RATE_LIMIT_PER_MINUTE: ${KONG_LLM_RATE_LIMIT_PER_MINUTE:-600}
      EMBED_MODEL: text-embedding-3-small
    healthcheck:
      test: ["CMD", "kong", "health"]
      interval: 5s
      timeout: 5s
      retries: 10
      start_period: 10s

""" % sys.argv[2]

assert text.count("\nvolumes:\n") == 1
text = text.replace("\nvolumes:\n", "\n" + KONG + "volumes:\n")
print(text + "\nnetworks:\n  default:\n    internal: true\n", end="")
