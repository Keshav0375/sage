#!/usr/bin/env bash
# The unchanged tests of the worktree against the scratch kong/, compose config, and the E2-T9 tree.
set -u
cd "$(dirname "$0")"
HERE=$PWD
W=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T15
T9=/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T9
mkdir -p out
R=$HERE/root
rm -rf "$R"; mkdir -p "$R/docs/spikes" "$R/tests"
cp -R kong "$R/kong"
cp -R "$W/tests/kong" "$R/tests/kong"; rm -rf "$R/tests/kong/__pycache__"
cp "$W/docs/spikes/S-L1.md" "$R/docs/spikes/"
cp "$W/.env.example" "$W/.env.integration" "$W"/docker-compose*.yml "$R/"
(cd "$R" && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests/kong/test_render.py) >out/test_render_unchanged.txt 2>&1
# the three compose lines, after EMBED_MODEL in the kong service only
python3 -I - "$R/docker-compose.yml" <<'EOF'
import sys
p = sys.argv[1]
s = open(p).read()
line = "      EMBED_MODEL: ${EMBED_MODEL:-text-embedding-3-small}\n"
assert s.count(line) == 1
add = "".join(f"      {n}: ${{{n}:-}}\n" for n in ("LANGFUSE_HOST", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY"))
open(p, "w").write(s.replace(line, line + add))
EOF
(cd "$R" && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests/kong/test_render.py) >out/test_render_with_compose.txt 2>&1
# compose config: unset, empty, placeholder
show() { python3 -I -c 'import json,sys; e=json.load(sys.stdin)["services"]["kong"]["environment"]; print({k: v for k, v in e.items() if k.startswith("LANGFUSE")})'; }
CLEAN=(env -u LANGFUSE_HOST -u LANGFUSE_PUBLIC_KEY -u LANGFUSE_SECRET_KEY -u OPENAI_API_KEY -u KONG_LLM_API_KEY)
{
  echo "== .env.integration (no LANGFUSE keys)"
  (cd "$R" && "${CLEAN[@]}" docker compose --env-file .env.integration -f docker-compose.yml config --format json 2>"$HERE/out/compose_warn.txt" | show)
  echo "warnings: $(cat out/compose_warn.txt)"
  sed -e 's/^DB_USER=.*/DB_USER=fa_check/' -e 's/=REPLACE_ME/=check-unused-value/' -e 's/^DB_PASSWORD=.*/DB_PASSWORD=x/' -e 's/^KONG_LLM_HOST_PORT=.*/KONG_LLM_HOST_PORT=28316/' .env.example "$R/.env.example" 2>/dev/null | cat >/dev/null
  sed -e 's/^DB_USER=.*/DB_USER=fa_check/' -e 's/^DB_PASSWORD=.*/DB_PASSWORD=x/' -e 's/=REPLACE_ME/=check-unused-value/' -e 's/^KONG_LLM_HOST_PORT=.*/KONG_LLM_HOST_PORT=28316/' "$R/.env.example" >"$R/check.env"
  echo "== check_compose.sh style env"
  (cd "$R" && "${CLEAN[@]}" docker compose --env-file check.env -f docker-compose.yml config --format json 2>&1 | show)
  echo "== empty values"
  (cd "$R" && env LANGFUSE_HOST= LANGFUSE_PUBLIC_KEY= LANGFUSE_SECRET_KEY= docker compose --env-file .env.integration -f docker-compose.yml config --format json 2>&1 | show)
} >out/compose.txt 2>&1
# kong_healthy_with_plugin, the kong part of check_compose.sh
{
  cd "$R" && "${CLEAN[@]}" docker compose -p fa-t15c-compose --env-file check.env -f docker-compose.yml up -d --build --wait --wait-timeout 120 kong 2>&1 | tail -n 4
  "${CLEAN[@]}" docker compose -p fa-t15c-compose --env-file check.env -f docker-compose.yml ps --format json kong
  "${CLEAN[@]}" docker compose -p fa-t15c-compose --env-file check.env -f docker-compose.yml logs kong 2>&1 | grep entrypoint.sh
  "${CLEAN[@]}" docker compose -p fa-t15c-compose --env-file check.env -f docker-compose.yml down -v --rmi local 2>&1 | tail -n 3
  cd "$HERE"
} >out/compose_healthy.txt 2>&1
# check_kong.sh (both modes) on the scratch tree, renamed so it touches nothing shared
C="$R/tests/kong/check_kong.sh"
sed -i.bak -e 's|^IMAGE=.*|IMAGE=fa-t15c-check:local|' -e 's|^TLS="fa-kong-tls-\$\$"|TLS="fa-t15c-tls"|' \
  -e 's|^  KONG_LOG_LEVEL$|  KONG_LOG_LEVEL LANGFUSE_HOST LANGFUSE_PUBLIC_KEY LANGFUSE_SECRET_KEY|' \
  -e 's|-e KONG_LLM_API_KEY_NEXT="\$NEXT_KEY" -e KONG_OFFLINE_ROUTE_ENABLED="\$offline" "\$IMAGE"|-e KONG_LLM_API_KEY_NEXT="$NEXT_KEY" -e KONG_OFFLINE_ROUTE_ENABLED="$offline" -e LANGFUSE_HOST=https://langfuse.example -e LANGFUSE_PUBLIC_KEY=demo-lf-public -e LANGFUSE_SECRET_KEY=demo-lf-secret "$IMAGE"|' "$C"
diff "$C.bak" "$C" >out/check_kong.diff
(cd "$R" && env -u LANGFUSE_HOST -u LANGFUSE_PUBLIC_KEY -u LANGFUSE_SECRET_KEY COMPOSE_PROJECT_NAME=fa-t15c-check KONG_LLM_HOST_PORT=28315 bash tests/kong/check_kong.sh) >out/check_kong.log 2>&1
echo "rc=$?" >>out/check_kong.log
docker rmi -f fa-t15c-check:local fa-t15c-check-kong >/dev/null 2>&1
# E2-T9 worktree: which lines it edits
{
  git --no-optional-locks -C "$W" log --oneline -15
  echo "== E2-T15 status"; git --no-optional-locks -C "$W" status --short
  echo "== E2-T9"; git --no-optional-locks -C "$T9" log --oneline -5
  git --no-optional-locks -C "$T9" status --short
  echo "== E2-T9 diff against origin/master for compose and env"
  git --no-optional-locks -C "$T9" diff -U0 origin/master -- docker-compose.yml .env.example .env.integration kong tests/kong tests/compose
} >out/git.txt 2>&1
echo done
