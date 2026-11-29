import { expect, test } from 'claude-code/testing'

// The boss mod end to end through the engine's test kit. Nothing sits beneath the plugin, so each
// hook here stands for the engine: the file system holds one policy file and nothing else.
const POLICY = JSON.stringify({
  version: 9,
  main: { model: 'opus', effort: 'medium', max_concurrent: 2, may_spawn: ['coordinator'], spawns: ['Explore'] },
  agents: {
    'boss:researcher': { role: 'coordinator' },
    'researcher:web-scout': { role: 'worker', model: 'haiku' },
    'researcher:skeptic': { role: 'checker' },
  },
  checkers: ['researcher:skeptic'],
})

function engine(on) {
  let n = 0
  const files: Record<string, string> = {}
  on('fs.exists', (_, e) => ({ value: String(e.path ?? e).endsWith('policy.json') || String(e.path ?? e) in files }))
  on('fs.read', (_, e) => ({ value: String(e.path ?? e).endsWith('policy.json') ? POLICY : files[String(e.path ?? e)] ?? '' }))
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
