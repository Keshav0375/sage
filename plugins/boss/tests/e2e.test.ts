import { expect, test } from 'claude-code/testing'

// The sage root, found from this file (plugins/boss/tests/), so the test runs on any machine.
const ROOT = new URL('../../../', import.meta.url).pathname.replace(/\/$/, '')
// A snapshot of context/policy.json (version 2). The test kit has no file system, so the policy
// travels in the test; update it when the policy changes shape.
const POLICY_TEXT = "{\n  \"_doc\": \"The one policy of sage. The boss mod (plugins/boss) enforces it on every spawn, model request and tool call. Roles give defaults; agents override. Decision order: plugins/factory/skills/software-factory/references/policy.md. Change a number here and the next spawn follows it, with no prompt edit. Bump version when you change a rule.\",\n  \"version\": 2,\n  \"main\": {\n    \"_doc\": \"The boss: the main loop. It decides and routes. It spawns coordinators, plus Explore for a quick search.\",\n    \"model\": \"opus\",\n    \"effort\": \"medium\",\n    \"max_concurrent\": 3,\n    \"may_spawn\": [\"coordinator\"],\n    \"spawns\": [\"Explore\"]\n  },\n  \"roles\": {\n    \"coordinator\": {\n      \"_doc\": \"Reason only: split, brief, verify, decide. No product writes, no shell. They write briefs and decisions under the workflow folder.\",\n      \"model\": \"opus\",\n      \"effort\": \"medium\",\n      \"max_concurrent\": 3,\n      \"timeout_min\": 90,\n      \"may_spawn\": [\"worker\", \"checker\"],\n      \"tools_deny\": [\"Edit\", \"NotebookEdit\", \"Bash\"],\n      \"write\": [\"memory/workflows/{workflow}/**\"]\n    },\n    \"worker\": {\n      \"_doc\": \"Do one task from one brief. Reply in 8 lines, detail in files.\",\n      \"model\": \"sonnet\",\n      \"effort\": \"low\",\n      \"max_concurrent\": 0,\n      \"timeout_min\": 20,\n      \"may_spawn\": [],\n      \"tools_deny\": [],\n      \"write\": [\"context/**\", \"memory/workflows/{workflow}/**\"]\n    },\n    \"checker\": {\n      \"_doc\": \"Verify one output against done-when with evidence. Never fix what they check. Write reports only.\",\n      \"model\": \"sonnet\",\n      \"effort\": \"medium\",\n      \"max_concurrent\": 0,\n      \"timeout_min\": 20,\n      \"may_spawn\": [],\n      \"tools_deny\": [\"Edit\", \"NotebookEdit\"],\n      \"write\": [\"context/.runtime/**\", \"context/*/library/**\", \"memory/workflows/{workflow}/**\"]\n    }\n  },\n  \"default_role\": \"worker\",\n  \"agents\": {\n    \"boss:researcher\": { \"role\": \"coordinator\" },\n    \"boss:designer\": { \"role\": \"coordinator\" },\n    \"boss:planner\": { \"role\": \"coordinator\" },\n    \"boss:executor\": { \"role\": \"coordinator\", \"timeout_min\": 180 },\n    \"boss:reviewer\": { \"role\": \"coordinator\" },\n\n    \"researcher:web-scout\": { \"role\": \"worker\", \"model\": \"haiku\", \"spawns\": [\"researcher:page-reader\"], \"max_concurrent\": 2, \"write\": [\"context/*/library/**\", \"context/.runtime/**\", \"memory/workflows/{workflow}/**\"] },\n    \"researcher:page-reader\": { \"role\": \"worker\", \"model\": \"haiku\", \"timeout_min\": 10, \"write\": [\"context/*/library/**\", \"context/.runtime/**\", \"memory/workflows/{workflow}/**\"] },\n    \"researcher:docs-reader\": { \"role\": \"worker\", \"model\": \"sonnet\", \"spawns\": [\"researcher:page-reader\"], \"max_concurrent\": 2, \"write\": [\"context/*/library/**\", \"context/.runtime/**\", \"memory/workflows/{workflow}/**\"] },\n    \"researcher:reference-scout\": { \"role\": \"worker\", \"model\": \"sonnet\", \"spawns\": [\"researcher:page-reader\"], \"max_concurrent\": 2, \"write\": [\"context/*/library/**\", \"context/.runtime/**\", \"memory/workflows/{workflow}/**\"] },\n    \"researcher:paper-scout\": { \"role\": \"worker\", \"model\": \"sonnet\", \"effort\": \"medium\", \"spawns\": [\"researcher:page-reader\"], \"max_concurrent\": 2, \"write\": [\"context/*/library/**\", \"context/.runtime/**\", \"memory/workflows/{workflow}/**\"] },\n    \"researcher:solution-architect\": { \"role\": \"worker\", \"model\": \"sonnet\", \"effort\": \"high\", \"timeout_min\": 30, \"write\": [\"context/*/library/**\", \"context/.runtime/**\", \"memory/workflows/{workflow}/**\"] },\n    \"researcher:arch-writer\": { \"role\": \"worker\", \"model\": \"sonnet\", \"effort\": \"medium\", \"timeout_min\": 40, \"write\": [\"context/*/arch/**\", \"context/*/library/**\", \"memory/workflows/{workflow}/**\"] },\n    \"researcher:ticket-writer\": { \"role\": \"worker\", \"model\": \"sonnet\", \"effort\": \"medium\", \"timeout_min\": 30, \"write\": [\"context/*/epic/**\", \"memory/workflows/{workflow}/**\"] },\n    \"researcher:publisher\": { \"role\": \"worker\", \"model\": \"haiku\", \"timeout_min\": 40, \"write\": [\"context/*/epic/**\", \"context/.runtime/**\", \"memory/workflows/{workflow}/**\"] },\n    \"researcher:skeptic\": { \"role\": \"checker\", \"model\": \"sonnet\", \"effort\": \"high\" },\n\n    \"builder:fetcher\": { \"role\": \"worker\", \"model\": \"sonnet\", \"write\": [\"context/.runtime/**\", \"memory/workflows/{workflow}/**\"] },\n    \"builder:brancher\": { \"role\": \"worker\", \"model\": \"haiku\", \"write\": [\"context/.runtime/**\", \"memory/workflows/{workflow}/**\"] },\n    \"builder:editor\": { \"role\": \"worker\", \"model\": \"sonnet\", \"effort\": \"high\", \"timeout_min\": 45, \"write\": [\"context/.runtime/**\", \"memory/workflows/{workflow}/**\"] },\n    \"builder:runner\": { \"role\": \"worker\", \"model\": \"sonnet\", \"effort\": \"low\", \"timeout_min\": 30, \"write\": [\"context/.runtime/**\", \"memory/workflows/{workflow}/**\"] },\n    \"builder:code-reviewer\": { \"role\": \"checker\", \"effort\": \"high\" },\n    \"builder:security-reviewer\": { \"role\": \"checker\" },\n    \"builder:warden\": { \"role\": \"checker\", \"effort\": \"low\" },\n    \"builder:verifier\": { \"role\": \"checker\" },\n\n    \"gimme-job:scout-lead\": { \"role\": \"coordinator\" },\n    \"gimme-job:analyst-lead\": { \"role\": \"coordinator\" },\n    \"gimme-job:writer-lead\": { \"role\": \"coordinator\" },\n    \"gimme-job:source-worker\": { \"role\": \"worker\", \"model\": \"haiku\", \"write\": [\"memory/resume/**\", \"memory/workflows/{workflow}/**\"] },\n    \"gimme-job:mail-worker\": { \"role\": \"worker\", \"model\": \"haiku\", \"write\": [\"memory/resume/**\", \"memory/workflows/{workflow}/**\"] },\n    \"gimme-job:signal-worker\": { \"role\": \"worker\", \"model\": \"haiku\", \"write\": [\"memory/resume/**\", \"memory/workflows/{workflow}/**\"] },\n    \"gimme-job:script-worker\": { \"role\": \"worker\", \"model\": \"haiku\", \"write\": [\"memory/resume/**\", \"memory/workflows/{workflow}/**\"] },\n    \"gimme-job:page-worker\": { \"role\": \"worker\", \"model\": \"haiku\", \"write\": [\"memory/resume/**\", \"memory/workflows/{workflow}/**\"] },\n    \"gimme-job:extract-worker\": { \"role\": \"worker\", \"model\": \"haiku\", \"write\": [\"memory/resume/**\", \"memory/workflows/{workflow}/**\"] },\n    \"gimme-job:evidence-worker\": { \"role\": \"worker\", \"model\": \"haiku\", \"write\": [\"memory/resume/**\", \"memory/workflows/{workflow}/**\"] },\n    \"gimme-job:jd-evaluator\": { \"role\": \"worker\", \"model\": \"sonnet\", \"write\": [\"memory/resume/**\", \"memory/workflows/{workflow}/**\"] },\n    \"gimme-job:gap-analyst\": { \"role\": \"worker\", \"model\": \"sonnet\", \"effort\": \"medium\", \"write\": [\"memory/resume/**\", \"memory/workflows/{workflow}/**\"] },\n    \"gimme-job:resume-writer\": { \"role\": \"worker\", \"model\": \"sonnet\", \"effort\": \"high\", \"write\": [\"memory/resume/**\", \"memory/workflows/{workflow}/**\"] },\n    \"gimme-job:layout-fixer\": { \"role\": \"worker\", \"model\": \"sonnet\", \"effort\": \"medium\", \"write\": [\"memory/resume/**\", \"memory/workflows/{workflow}/**\"] },\n    \"gimme-job:fact-checker\": { \"role\": \"checker\", \"write\": [\"memory/resume/**\", \"memory/workflows/{workflow}/**\"] },\n    \"gimme-job:blind-judge\": { \"role\": \"checker\", \"effort\": \"high\" },\n\n    \"Explore\": { \"role\": \"worker\", \"model\": \"haiku\", \"timeout_min\": 10, \"write\": [] },\n    \"general-purpose\": { \"role\": \"worker\", \"model\": \"sonnet\", \"effort\": \"medium\" },\n    \"Plan\": { \"role\": \"checker\", \"model\": \"sonnet\", \"effort\": \"medium\" }\n  },\n  \"checkers\": [\n    \"researcher:skeptic\",\n    \"builder:code-reviewer\", \"builder:security-reviewer\", \"builder:warden\", \"builder:verifier\",\n    \"gimme-job:fact-checker\", \"gimme-job:blind-judge\",\n    \"Plan\"\n  ],\n  \"budgets\": {\n    \"_doc\": \"USD caps. At the cap, spawns stop and the boss asks Keshav. max_depth: boss 0, coordinator 1, worker 2, leaf 3.\",\n    \"workflow_usd\": 30,\n    \"worker_usd\": 3,\n    \"max_workers_per_workflow\": 60,\n    \"max_depth\": 3\n  },\n  \"retry\": {\n    \"_doc\": \"Attempt 2 of the same agent type on the same step climbs one model step. Past max_attempts: the step fails with a reason.\",\n    \"max_attempts\": 2,\n    \"escalate\": [\"haiku\", \"sonnet\", \"opus\"]\n  },\n  \"prices\": {\n    \"_doc\": \"USD per million tokens, from the Claude API model table (2026-11): Opus 5.5, Sonnet 5.5, Haiku 5.5. cache_write is 1.25x input (5-minute cache); Haiku cache_read assumed 0.1x input. Check before relying on cost numbers.\",\n    \"opus\": { \"input\": 4, \"output\": 20, \"cache_write\": 5, \"cache_read\": 0.2 },\n    \"sonnet\": { \"input\": 2, \"output\": 10, \"cache_write\": 2.5, \"cache_read\": 0.1 },\n    \"haiku\": { \"input\": 0.1, \"output\": 0.5, \"cache_write\": 0.125, \"cache_read\": 0.01 },\n    \"fable\": { \"input\": 8, \"output\": 40, \"cache_write\": 10, \"cache_read\": 0.2 }\n  },\n  \"capabilities\": {\n    \"research\": { \"lead\": \"boss:researcher\", \"skills\": [\"researcher:research\"], \"when\": \"research a topic, sources, prior art, papers, docs for a project\" },\n    \"design\": { \"lead\": \"boss:designer\", \"skills\": [\"researcher:architect\", \"researcher:decide\", \"researcher:validate\"], \"when\": \"architecture, ADRs, diagrams, deep-dives from research\" },\n    \"plan\": { \"lead\": \"boss:planner\", \"skills\": [\"researcher:plan\", \"researcher:publish\", \"researcher:board\"], \"when\": \"epics and tickets, GitHub Project with the design linked\" },\n    \"build\": { \"lead\": \"boss:executor\", \"skills\": [\"builder:build\"], \"when\": \"build an epic or tickets: branch, code, tests, PR, land\" },\n    \"review\": { \"lead\": \"boss:reviewer\", \"skills\": [\"builder:status\"], \"when\": \"review code, a PR, or verify a ticket\" },\n    \"jobs\": { \"lead\": \"gimme-job:scout-lead\", \"skills\": [\"gimme-job:run\", \"gimme-job:scan\", \"gimme-job:rank\", \"gimme-job:improve\"], \"when\": \"find jobs, rank them, rewrite the resume, judge it\" }\n  }\n}\n"

// One research workflow through the real mod and the real context/policy.json: denials, a failed
// worker, an escalated retry, provenance, the maker/checker rule, cost and the KPI cards.
test('end to end: a research workflow under the sage policy', async ($, on) => {
  const files: Record<string, string> = {}
  const policyText = String(globalThis.__POLICY ?? '')
  const norm = (e) => String(e?.path ?? e)
  on('fs.exists', (_, e) => {
    const p = norm(e)
    return { value: p in files || Object.keys(files).some((k) => k.startsWith(p + '/')) }
  })
  on('fs.read', (_, e) => ({ value: files[norm(e)] ?? '' }))
  on('fs.write', (_, e) => { files[String(e.path)] = String(e.text); return { value: undefined } })
  on('fs.list', (_, e) => {
    const p = norm(e) + '/'
    const names = new Map()
    for (const k of Object.keys(files)) if (k.startsWith(p)) { const rest = k.slice(p.length); const [n, ...more] = rest.split('/'); names.set(n, more.length ? 'dir' : 'file') }
    return { value: [...names].map(([name, kind]) => ({ name, kind })) }
  })
  on('store.set', () => ({ value: undefined }))
  on('store.get', () => ({ value: undefined }))
  on('session.id', () => ({ value: 'demo-session' }))
  on('session.cwd', () => ({ value: ROOT }))
  on('env.get', () => ({ value: '/home/k' }))
  on('tool.register', () => ({ value: { tool: 'x' } }))
  on('command.register', () => ({ value: { command: 'sage-board' } }))
  on('ui.toast', () => ({ value: undefined }))
  on('clock.every', () => ({ value: undefined }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  let n = 0
  on('agent.spawn', (_, e) => ({ model: e.model ?? 'claude-sonnet-5-5', agentId: `a${++n}` }))
  on('agent.report', (_, e) => ({ text: e.text }))
  on('tool.call', () => ({ result: 'ok' }))
  on('turn.step', async function* ($$, e, next) { yield* []; return { turnId: e.turnId, index: e.index, answer: '', toolUses: [], usage: { ...globalThis.__USAGE, model: e.model }, stopReason: 'end_turn' } as any })

  files[`${ROOT}/context/policy.json`] = POLICY_TEXT
  await $.session.start({ cwd: ROOT, surface: 'desktop', isInteractive: true })

  let idx = 0
  const spend = async (agentId, model, input, output, cacheRead) => {
    globalThis.__USAGE = { input_tokens: input, output_tokens: output, cache_read_input_tokens: cacheRead, cache_creation_input_tokens: 0 }
    const s = $.turn.step({ agentId, model, effort: 'medium', turnId: 't', index: ++idx, messageCount: 1 } as any)
    for await (const _ of s) {}
  }
  const call = (x) => $.tool.call(x).catch((err) => ({ deny: String(err) }))
  const sp = (x) => $.agent.spawn({ description: 'd', ...x })
  const rep = (agentId, subagentType, text, status = 'completed') => $.agent.report({ agentId, subagentType, provider: { plugin: 'engine', tier: 'core' }, status, text } as any)

  const start = await call({ tool: 'mcp__boss__workflow_start', goal: 'Research RAG evaluation sets for finadvisor (US, EU, UK)', project: 'finadvisor', done_when: ['every question answered with a source', 'skeptic GREEN', 'synthesis in library/research/r5'], steps: [{ id: 'research', owner: 'boss:researcher' }, { id: 'design', owner: 'boss:designer' }] })
  const wf = String(JSON.stringify(start).match(/wf-\d{8}-\d{4}-[0-9a-f]{4}/)?.[0])
  const H = (step, attempt = 1) => `workflow: ${wf}  step: ${step}  attempt: ${attempt}\ngoal: x`
  await spend(undefined, 'claude-opus-5-5', 30000, 2500, 180000)
  const c = await sp({ subagentType: 'boss:researcher', prompt: H('research') })
  await sp({ subagentType: 'researcher:web-scout', prompt: H('research') })            // boss → worker: denied
  await call({ tool: 'Edit', file_path: `${ROOT}/context/finadvisor/arch/a.md`, old_string: 'a', new_string: 'b', agentId: c.agentId }) // coordinator edit: denied
  await spend(c.agentId, 'claude-opus-5-5', 20000, 3000, 120000)
  const w1 = await sp({ subagentType: 'researcher:web-scout', prompt: H('research'), parentAgentId: c.agentId })
  const w2 = await sp({ subagentType: 'researcher:docs-reader', prompt: H('research'), parentAgentId: c.agentId })
  const w3 = await sp({ subagentType: 'researcher:paper-scout', prompt: H('research'), parentAgentId: c.agentId })
  await sp({ subagentType: 'researcher:reference-scout', prompt: H('research'), parentAgentId: c.agentId }) // 4th at once: denied
  await spend(w1.agentId, 'haiku', 60000, 4000, 200000)
  await spend(w2.agentId, 'sonnet', 50000, 5000, 150000)
  await spend(w3.agentId, 'sonnet', 40000, 3000, 90000)
  await call({ tool: 'Write', file_path: `${ROOT}/context/finadvisor/library/research/r5/web.md`, content: 'x'.repeat(4200), agentId: w1.agentId })
  await call({ tool: 'Write', file_path: `${ROOT}/context/finadvisor/library/research/r5/docs.md`, content: 'x'.repeat(6100), agentId: w2.agentId })
  await call({ tool: 'Write', file_path: `${ROOT}/context/finadvisor/arch/hack.md`, content: 'x', agentId: w1.agentId }) // outside its paths: denied
  await rep(w1.agentId, 'researcher:web-scout', 'EVIDENCE context/finadvisor/library/research/r5/web.md')
  await rep(w2.agentId, 'researcher:docs-reader', 'EVIDENCE context/finadvisor/library/research/r5/docs.md')
  await rep(w3.agentId, 'researcher:paper-scout', 'FAILED no peer-reviewed advisor-regulation QA set found')
  const w4 = await sp({ subagentType: 'researcher:paper-scout', prompt: H('research', 2), parentAgentId: c.agentId }) // retry, escalated
  await spend(w4.agentId, 'opus', 35000, 4000, 80000)
  await call({ tool: 'Write', file_path: `${ROOT}/context/finadvisor/library/research/r5/papers.md`, content: 'x'.repeat(5000), agentId: w4.agentId })
  await rep(w4.agentId, 'researcher:paper-scout', 'EVIDENCE context/finadvisor/library/research/r5/papers.md')
  const g = await sp({ subagentType: 'general-purpose', prompt: H('research'), parentAgentId: c.agentId })
  await spend(g.agentId, 'sonnet', 45000, 6000, 60000)
  await call({ tool: 'Write', file_path: `${ROOT}/context/finadvisor/library/research/r5/synthesis.md`, content: 'x'.repeat(9000), agentId: g.agentId })
  await rep(g.agentId, 'general-purpose', 'DONE context/finadvisor/library/research/r5/synthesis.md')
  const k = await sp({ subagentType: 'researcher:skeptic', prompt: H('research'), parentAgentId: c.agentId })
  await spend(k.agentId, 'sonnet', 30000, 2500, 50000)
  await rep(k.agentId, 'researcher:skeptic', 'VERDICT GREEN 5/5 questions met with sources')
  await rep(c.agentId, 'boss:researcher', 'DONE context/finadvisor/library/research/r5/synthesis.md')
  const self = await call({ tool: 'mcp__boss__step', step: 'research', status: 'done', artifacts: ['context/finadvisor/library/research/r5/synthesis.md'], verified_by: g.agentId })
  const ok = await call({ tool: 'mcp__boss__step', step: 'research', status: 'done', artifacts: ['context/finadvisor/library/research/r5/synthesis.md'], verified_by: k.agentId })
  await spend(undefined, 'claude-opus-5-5', 15000, 1200, 220000)
  const appr = await call({ tool: 'mcp__boss__approval', question: 'FINRA terms forbid ML use of the rulebook: drop it or license it?' })

  const out: Record<string, string> = { self: JSON.stringify(self), ok: JSON.stringify(ok) }
  for (const card of ['workflow', 'overview', 'cost', 'workers', 'policy', 'failures']) out[card] = JSON.parse(JSON.stringify(await call({ tool: 'mcp__boss__kpi', card }))).result ?? JSON.stringify(await call({ tool: 'mcp__boss__kpi', card }))
  await $.command.run({ command: 'sage-board', args: '' } as any).catch(() => {})
  out.wfjson = Object.entries(files).filter(([p]) => p.endsWith('workflow.json')).map(([, t]) => t).join('')
  out.latest = files[`${ROOT}/memory/kpi/latest.json`] ?? ''
  out.ledger = files[`${ROOT}/memory/workflows/${wf}/artifacts.jsonl`] ?? ''
  out.failmem = files[`${ROOT}/memory/failures.jsonl`] ?? ''
  out.events = Object.entries(files).filter(([p]) => p.includes('/memory/events/')).map(([, t]) => t).join('')
  expect(out.self).toContain('is not a checker')
  expect(out.ok).toContain('research: done')
  expect(out.workflow).toContain('verified by')
  expect(out.overview).toContain('policy denials: 5')
  expect(out.policy).toMatch(/spawn-rule: 1[\s\S]*tool: 1[\s\S]*concurrency: 1[\s\S]*write-path: 1[\s\S]*verification: 1/)
  expect(out.workers).toContain('retries: 1')
  expect(out.failures).toContain('no peer-reviewed advisor-regulation QA set found')
  expect(out.cost).toMatch(/Cost · \$[1-9]/)
  expect(out.ledger.trim().split('\n').length).toBe(4)
  expect(out.ledger).toContain('"agent_type":"researcher:paper-scout","model":"opus"')
  expect(JSON.parse(out.latest).cards.length).toBeGreaterThan(5)
  expect(String(appr)).toBeDefined()
})
