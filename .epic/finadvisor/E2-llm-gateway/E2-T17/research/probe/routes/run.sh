#!/bin/sh
# Runs probe.py with the worktree's poetry environment; writes probe.out beside it. No Docker.
W=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T17/backend
P=/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T17/research/probe/routes
cd "$W" || exit 1
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$W"
{
  poetry env info --path
  poetry run python "$P/probe.py"
} > "$P/probe.out" 2>&1
echo "exit $?"
