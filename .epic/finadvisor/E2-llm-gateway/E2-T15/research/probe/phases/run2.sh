#!/usr/bin/env bash
# Second run with the final sketch: run.sh with the header-limit and abort cases added.
set -u
C="$(cd "$(dirname "$0")" && pwd)"
# The stub's own 100-header limit must not hide what Kong forwards.
python3 -I - "$C" <<'PYEOF'
import sys
from pathlib import Path

c = Path(sys.argv[1])
stub = c / "stub" / "probe_stub.py"
text = stub.read_text()
if "_MAXHEADERS" not in text:
    stub.write_text(text.replace("import json\n", "import http.client\nimport json\n")
                    .replace('REPLY_MARK = ', 'http.client._MAXHEADERS = 5000\nREPLY_MARK = '))
run = (c / "run.sh").read_text()
run = run.replace('OUT="$C/out"', 'OUT="$C/out2"')
run = run.replace("start_kong 1\n", 'docker exec "$STUB" python /stub/client2.py >"$OUT/client-extra.txt" 2>&1\n'
                  'sleep 2\ndocker logs "$KONG" >"$OUT/kong-main.log" 2>&1\nstart_kong 1\n')
(c / "run2.gen.sh").write_text(run)
PYEOF
bash "$C/run2.gen.sh"
