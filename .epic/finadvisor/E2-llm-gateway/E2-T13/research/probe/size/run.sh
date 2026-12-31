#!/bin/sh
# Dummy values: Settings only has to validate; nothing connects to anything.
W=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T13/backend
P=/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T13/research/probe/size
cd "$W" && env DB_HOST=localhost DB_NAME=x DB_USER=x DB_PASSWORD=x DB_POOL_SIZE=5 \
  DB_STATEMENT_TIMEOUT_MS=1000 KONG_LLM_API_KEY=dummy PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. \
  /Users/keshav/Projects/FinAdvisor/backend/.venv/bin/python "$P/measure.py" > "$P/measure.out" 2>&1
echo "exit=$?"
cat "$P/measure.out"
