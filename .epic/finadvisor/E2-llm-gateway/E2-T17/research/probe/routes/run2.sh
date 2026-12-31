#!/bin/sh
# Runs probe2.py with the worktree's poetry environment; writes probe2.out beside it.
W=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T17/backend
P=/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T17/research/probe/routes
cd "$W" || exit 1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$W" poetry run python "$P/probe2.py" > "$P/probe2.out" 2>&1
echo "exit $?"
