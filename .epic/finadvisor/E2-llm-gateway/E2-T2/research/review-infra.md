PASS
verdict: PASS
sha: b9d8964474381cb2d19e691c58bf1533e2387a87

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| (none) | | No new defect found in up.sh or kong-live.yml from the fix commit. | | |

## Findings of the first review (infra)

All runs: `python3 factory/sde/scripts/worktree.py run E2-T2 --slot compose -- bash <scratch>/probe.sh` (OrbStack, bash 3.2.57), wrapper exit 0.

**1 (port 8100): FIXED** (`backend/scripts/spikes/s_k1/up.sh:81-85`)
- Own python listener on 127.0.0.1:8100, then `up.sh stub`: `up.sh: another process listens on 127.0.0.1:8100; stop it first; nothing was started`, `exit 1`, `containers=[] networks=[]`, `listener alive`, `listener log: []`. No "ready" line.
- Port free: `run 0 exit 0`, "Kong is ready". Then 8 more `up.sh stub` over its own running stack: `run 1 exit 0` to `run 8 exit 0`. No false "port busy".

**2 (apikey on embeddings): FIXED** (`backend/scripts/spikes/s_k1/kong-live.yml:68-71`)
- POSTs with `apikey: dummy-leak` and `Authorization: Bearer client-leak`: `answer 200`, `degrade 200`, `aux 200`, `embeddings 200` (header spelled `ApiKey`), `embeddings-noauth 200` (no client Authorization), `subpath 404`.
- `/__requests` inside the stub: 3 x `/v1/chat/completions apikey= None authorization= Bearer demo-stub`, 2 x `/v1/embeddings apikey= None authorization= Bearer demo-stub`.

## Checked and fine
- Both scripts without `--live`: `s_l1 exit 0` (spend estimate $0.5116 of $1.00, stub usage), `s_e1 --rerank-n 20 exit 0`. S-L1.md UNVERIFIED=25, `Verdict: PASS`=0, 6 x `FAIL (not measured)`. S-E1.md UNVERIFIED=11, PASS=0, 5 x `FAIL (not measured)`. The new stub-id check does not stop a real stub run.
- New refusals: `s_l1.py --live` against the stub -> `--live reached the stub; nothing was written`, exit 1; `--out <missing folder>/x.md` -> `not a file in an existing folder`, exit 2; neither wrote a note.
- Live recipe in both rendered notes ends with `bash scripts/spikes/s_k1/up.sh down`, and the apikey sentence matches what the stub recorded.
- `up.sh down`: exit 0, `containers=[] networks=[]` for label fa.spike=s-k1-live.
- `up.sh live` with no key, `'   '`, `''`: `OPENAI_API_KEY is blank; nothing was started`, exit 2 each, nothing left.
- `docker ps -a` and `docker network ls` before vs after: identical (rc-e2t2-12153 objects untouched). Own listener stopped; nothing on 8100; worktree clean.
- `shellcheck up.sh` exit 0; `bash -n up.sh` exit 0.

## Not checked
- `up.sh live` with a non-blank key, `--live` against OpenAI: forbidden by the brief. UNVERIFIED until E9.
- The not-from-the-stub refusal against a live-mode Kong: needs a non-stub upstream; not run here (read only: `s_l1.py:441-442`, `s_e1.py:277-280`).
- Port check on Docker Desktop or Linux: only OrbStack here.
- pytest, ruff, mypy: other lenses.
