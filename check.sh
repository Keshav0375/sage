#!/bin/sh
# All checks that need no AI. CI runs this file on each PR. `./check.sh fast` leaves out the long sde tests.
cd "$(dirname "$0")" || exit 1
bad=''
run() {
  name=$1; shift
  if out=$("$@" 2>&1); then echo "ok    $name"; else echo "FAIL  $name"; echo "$out" | tail -40; bad="$bad [$name]"; fi
}
run policy python3 -I plugins/boss/scripts/check_policy.py
run repository python3 -I plugins/boss/scripts/check_repo.py
run secrets gitleaks git . --no-banner --redact --ignore-gitleaks-allow --log-opts=origin/main..HEAD
for p in plugins/*/ factory/sde/; do run "valid $p" claude plugin validate "./$p"; done
run 'check_repo test' python3 -I plugins/boss/tests/test_check_repo.py
run 'sync_state test' python3 -I plugins/boss/tests/test_sync_state.py
run 'sde policy test' node --experimental-strip-types plugins/boss/tests/test_sde_policy.mjs
run 'boss tests' sh -c 'cd plugins/boss && claude plugin test'
run 'sde blueprint' python3 -I factory/sde/scripts/engine.py check
run 'gimme-job tests' sh -c "cd plugins/gimme-job && python3 -m unittest discover -s tests -t . -p 'test_*.py'"
[ "$1" = fast ] || run 'sde tests' python3 -I -m unittest discover -s factory/sde/tests
[ -z "$bad" ] || { echo "failed:$bad"; exit 1; }
echo 'all checks passed'
