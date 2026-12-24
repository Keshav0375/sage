import { expect, test } from 'claude-code/testing'

// The boss mod end to end through the engine's test kit. Nothing sits beneath the plugin, so each
// hook here stands for the engine: the file system holds one policy file and nothing else.
const POLICY = JSON.stringify({
  version: 9,
  main: { model: 'opus', effort: 'medium', max_concurrent: 2, may_spawn: ['scope', 'coordinator'], spawns: ['Explore'] },
  agents: {
    'boss:researcher': { role: 'coordinator', model: 'opus' },
    'researcher:web-scout': { role: 'worker', model: 'haiku' },
    'researcher:skeptic': { role: 'checker' },
  },
  checkers: ['researcher:skeptic'],
})

// `disk` holds files found by path suffix, e.g. a workflow.json from before a plugin reload.
function engine(on, disk: Record<string, string> = { 'policy.json': POLICY }) {
  let n = 0
  const files: Record<string, string> = {}
  const onDisk = (path: string) => Object.entries(disk).find(([k]) => path.endsWith(k))?.[1]
  on('fs.exists', (_, e) => ({ value: onDisk(String(e.path ?? e)) !== undefined || String(e.path ?? e) in files }))
  on('fs.read', (_, e) => ({ value: onDisk(String(e.path ?? e)) ?? files[String(e.path ?? e)] ?? '' }))
  on('fs.write', (_, e) => {
    files[String(e.path)] = String(e.text)
    return { value: undefined }
  })
  on('fs.list', () => ({ value: [] }))
  on('store.set', () => ({ value: undefined }))
  on('store.get', () => ({ value: undefined }))
  on('agent.spawn', (_, e) => ({ model: e.model ?? 'claude-sonnet-5-5', agentId: `a${++n}` }))
  on('agent.report', (_, e) => ({ text: e.text }))
  on('tool.call', () => ({ result: 'ran' }))
  return files
}

const text = (r: unknown) => JSON.stringify(r)

test('the boss may spawn a coordinator, not a worker; the coordinator runs on the policy tier', async ($, on) => {
  engine(on)
  const ok = await $.agent.spawn({ subagentType: 'boss:researcher', prompt: 'goal: x', description: 'r' })
  expect(ok).toMatchObject({ model: 'opus', agentId: 'a1' })
  const no = await $.agent.spawn({ subagentType: 'researcher:web-scout', prompt: 'goal: x', description: 's' })
  expect(text(no)).toContain('may not spawn researcher:web-scout')
})

test('a coordinator may spawn a worker on Haiku, and may not edit or use the shell', async ($, on) => {
  engine(on)
  const c = await $.agent.spawn({ subagentType: 'boss:researcher', prompt: 'goal: x', description: 'r' })
  const w = await $.agent.spawn({ subagentType: 'researcher:web-scout', prompt: 'goal: y', description: 's', parentAgentId: c.agentId })
  expect(w).toMatchObject({ model: 'haiku' })
  const edit = await $.tool.call({ tool: 'Edit', file_path: '/repo/context/p/arch/a.md', old_string: 'a', new_string: 'b', agentId: c.agentId }).catch((err) => ({ deny: String(err) }))
  expect(text(edit)).toContain('may not use Edit')
  const bash = await $.tool.call({ tool: 'Bash', command: 'ls', agentId: c.agentId }).catch((err) => ({ deny: String(err) }))
  expect(text(bash)).toContain('may not use Bash')
  const read = await $.tool.call({ tool: 'Read', file_path: '/repo/README.md', agentId: c.agentId }).catch((err) => ({ deny: String(err) }))
  expect(text(read)).toContain('ran')
})

test('a step cannot be done without a checker; a completed checker verifies it', async ($, on) => {
  engine(on)
  const start = await $.tool.call({ tool: 'mcp__boss__workflow_start', goal: 'g', done_when: ['d'], steps: [{ id: 'research', owner: 'boss:researcher' }] })
  const id = String(text(start).match(/wf-\d{8}-\d{4}-[0-9a-f]{4}/)?.[0])
  expect(id).toContain('wf-')
  const noCheck = await $.tool.call({ tool: 'mcp__boss__step', step: 'research', status: 'done', artifacts: ['context/p/library/a.md'] })
  expect(text(noCheck)).toContain('No agent declares its own success')
  const c = await $.agent.spawn({ subagentType: 'boss:researcher', prompt: `workflow: ${id}  step: research`, description: 'r' })
  const k = await $.agent.spawn({ subagentType: 'researcher:skeptic', prompt: `workflow: ${id}  step: research`, description: 'k', parentAgentId: c.agentId })
  await $.agent.report({ agentId: k.agentId, subagentType: 'researcher:skeptic', provider: { plugin: 'engine', tier: 'core' }, status: 'completed', text: 'VERDICT GREEN all met' })
  const done = await $.tool.call({ tool: 'mcp__boss__step', step: 'research', status: 'done', artifacts: ['context/p/library/a.md'], verified_by: k.agentId })
  expect(text(done)).toContain('research: done')
})

test('the trace holds every spawn with its route, every tool call (the boss too) and forks', async ($, on) => {
  const files = engine(on)
  on('session.id', () => ({ value: 's1' }))
  for (const ev of ['tool.register', 'command.register', 'clock.every', 'ui.toast']) on(ev as any, () => ({ value: undefined }))
  on('session.start', (_, e) => e)
  await $.session.start({ source: 'startup', cwd: '/repo' } as any)
  await $.tool.call({ tool: 'Read', file_path: '/repo/README.md' })
  const c = await $.agent.spawn({ subagentType: 'boss:researcher', prompt: 'goal: x', description: 'r' })
  // the Agent tool's own model parameter is held to the ceiling like a brief line
  const w = await $.agent.spawn({ subagentType: 'researcher:skeptic', prompt: 'workflow: -  step: s  model: opus', description: 'k', parentAgentId: c.agentId, model: 'opus' })
  expect(w).toMatchObject({ model: 'sonnet' })
  const h = await $.agent.spawn({ subagentType: 'researcher:web-scout', prompt: 'step: s  model: haiku  effort: low', description: 's', parentAgentId: c.agentId })
  expect(h).toMatchObject({ model: 'haiku' })
  await $.tool.call({ tool: 'mcp__boss__workflow_start', goal: 'g', done_when: ['d'], steps: [{ id: 's', owner: 'boss:researcher' }] })
  await $.agent.spawn({ subagentType: 'fork', prompt: 'x', description: 'f', fork: true })
  const trace = Object.entries(files).filter(([k]) => k.includes('/events/')).map(([, v]) => v).join('')
  expect(trace).toContain('"tool":"Read"')
  expect(trace).toContain('"agent":"boss"')
  expect(trace).toContain('"route":{"model":"clamped","effort":"default"}')
  expect(trace).toContain('"route":{"model":"asked","effort":"asked"}')
  expect(trace).toContain('"fork":true')
  expect(trace).toContain('"tool":"mcp__boss__workflow_start"')
})

test('after a plugin reload, a coordinator found in its workflow record may still spawn a worker', async ($, on) => {
  const id = 'wf-20260101-0000-abcd'
  const wf = JSON.stringify({ id, status: 'active', steps: [{ id: 's', owner: 'boss:researcher', status: 'running' }], agents: { c9: { id: 'c9', type: 'boss:researcher', role: 'coordinator', depth: 1, status: 'running' } } })
  engine(on, { 'policy.json': POLICY, [`/workflows/${id}/workflow.json`]: wf })
  const w = await $.agent.spawn({ subagentType: 'researcher:web-scout', prompt: `workflow: ${id}  step: s`, description: 's', parentAgentId: 'c9' })
  expect(w).toMatchObject({ model: 'haiku' })
})

test('at the agent cap a spawn gives the prompt for a new chat; resume in a new chat starts a full budget', async ($, on) => {
  const id = 'wf-20260101-0000-abcd'
  const agents = { a: { id: 'a', type: 'researcher:skeptic', role: 'checker', depth: 2, status: 'completed' } }
  const wf = JSON.stringify({ id, goal: 'g', session: 'old', status: 'active', usd: 7, steps: [{ id: 's', status: 'running' }], agents })
  const policy = JSON.stringify({ ...JSON.parse(POLICY), budgets: { max_workers_per_workflow: 1 }, brief_required: ['goal'] })
  engine(on, { 'policy.json': policy, [`/workflows/${id}/workflow.json`]: wf })
  const spawn = (prompt: string) => $.agent.spawn({ subagentType: 'boss:researcher', prompt, description: 'r' })
  const brief = `workflow: ${id}  step: s\ngoal: x`
  expect(text(await spawn(`workflow: ${id}  step: s`))).toContain('has no valid')
  expect(text(await spawn(brief))).toContain(`Continue workflow ${id}`)
  expect(text(await $.tool.call({ tool: 'mcp__boss__status', resume: id }))).toContain('this chat: $0.00; 0 agents')
  expect(await spawn(brief)).toMatchObject({ model: 'opus' })
  // the same chat cannot fill its budget again
  await $.tool.call({ tool: 'mcp__boss__status', resume: id })
  expect(text(await spawn(brief))).toContain(`Continue workflow ${id}`)
})
