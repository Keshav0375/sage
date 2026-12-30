verdict: PASS
sha: 0146b0906d671eca65e95e4cc17ed55f041143db

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/scripts/spikes/s_k1/run.sh:52 | the docker network is not `--internal`; only the alias at run.sh:54 keeps `api.openai.com` on the stub | From Docker DNS behaviour, not measured: if the stub container died during the defaults phase, the name would resolve publicly. Only `Bearer demo-<random>` and test text could be sent (no real key is in the containers). Check: `grep -n 'network create' run.sh` | none needed for a throwaway spike |

No blocker or fix findings.

## Checked and fine
Runs used copies of `s_k1` under `/private/tmp/claude-501/s/498598513722/scratchpad/rev-sec/`, started by `drive.py` there with `OPENAI_API_KEY=marker-not-a-key` and a private TMPDIR: `python3 drive.py <copy> run|INT|TERM`.

- Secrets: `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact .` -> `2 commits scanned.` / `no leaks found`.
- Caller's key: only `-e S_K1_AUTH_HEADER` (run.sh:76) and `-e OPENAI_TEST_PORT` reach a container. base run: `marker in output: False`, no `MARKER IN ENV` or `MARKER IN INSPECT` line for either container.
- Per-run value in output: base, mutA, mutB, fail, INT, TERM: `value in output: False`; `grep -ci "demo-\|Bearer demo" */out.txt` -> 0.
- Failed start (doubt 3): `bogus_top_level: true` added to kong.yml; the output shows Kong's `docker logs` (`error parsing declarative config file /opt/kong.yml ... could not run: Kong did not get ready`), `exit 2`, `value in output: False`. The stub is given no env value at all (run.sh:53-55).
- Temp dir (doubt 4): success, failed start, SIGINT and SIGTERM each gave `left in TMPDIR: []`, `left containers: none | networks: none`; exit 0 on success, 2 otherwise. `tmp files holding value/marker: []` (polled every 0.2 s).
- Ports (doubt 1): `docker inspect` HostIp and `docker port`: stub `8080/tcp -> 127.0.0.1:32851`, Kong `8000/tcp -> 127.0.0.1:32855 | 8100/tcp -> 127.0.0.1:32856`. Same shape in mutA and mutB; no other host address.
- Real host (doubt 2): defaults phase keeps `api.openai.com` on the stub (network alias run.sh:54, `OPENAI_TEST_PORT` -> `llm/drivers/shared.lua:93`); row 6 PASS there. Main phase has `upstream_url` = `openai-stub` on both routes.
- Kong phone-home: `anonymous_reports = on` by default and not overridden. Reports go to `kong-hf.konghq.com:61833` from a timer of `PING_INTERVAL = 3600` s (`reports.lua:30`, `init_worker`), so a run of this length sends none. Source reading, no packet capture.
- Row 13, mutation A (vault name -> `{vault://env/s-k1-no-such-var}`): row printed `FAIL`; `/llm/answer: status=200 stub saw the run's vault value: no`; `/llm/embeddings: status=200 stub saw the run's vault value: no`; `kong.yml: holds the vault reference: no; holds the value: no`; same for `defaults variant`. Row 6 also FAIL.
- Row 13, mutation B (both `auth:` blocks removed, only the caller's `Bearer not-the-key` goes up): row printed `FAIL` with the same four detail lines (`stub saw the run's vault value: no` on both routes). Row 6 also FAIL.
- Row 13, unmutated: `PASS`; `stub saw the run's vault value: yes` on both routes. The stub check compares the exact random value (`def row_13`, run.sh:500), independently of the file-text check, so it cannot pass on an unresolved reference or the caller's header.
- Outside input, injection, unbounded use, exposure: no product code or route; the only published ports are on 127.0.0.1; curl and http.client calls have timeouts.

## Not checked
- Identity spoofing, authorization, text leak in product logs/spans: no product route or app log in the diff.
- CI trust: no workflow change. Dependencies: no lock file change (pip-audit, npm audit not run). Images: no Dockerfile change (trivy not run).
- Outbound traffic: no packet capture.
- SIGHUP, and a second signal during cleanup: not run.
- Stub start failure path (run.sh:61-64): not forced; the stub holds no value in env or logs (`log_message` is silent).
