# Run S-L1 and S-E1 live

- Type: spike. Epic: E9 (D5). Needs a human: yes, an OpenAI key with credit.
- Why: E2-T2 merged on the stub; every number in `docs/spikes/S-L1.md` and `S-E1.md` is UNVERIFIED and `KONG_LLM_RATE_LIMIT_PER_MINUTE` is TBD (E2-T5 uses 600).
- Do, from `backend/` with `OPENAI_API_KEY` set: `bash scripts/spikes/s_k1/up.sh live`; `s_l1.py --live --out ../docs/spikes/S-L1.md`; `s_e1.py --live --out ../docs/spikes/S-E1.md`; `up.sh down` (Kong holds the key and asks for no apikey). The notes print the full command lines.
- Cost ESTIMATE: about $0.24 and $3.05; rerank is paced, 0.6 to 3.1 hours by tier. With `--hedge-ms 700` a full hedge can reach $8.27, so set `--budget-usd` above 8. A budget abort writes no note.
- Read `sentences=k/n` before a fallback: a row can fail only because fewer than 80% of the replies held a sentence (ASSUMPTION).
- Never run before: `up.sh live` with a key. If TLS to OpenAI fails, correct the CA path; do not switch verification off.
