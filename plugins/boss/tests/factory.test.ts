import { expect, test } from 'claude-code/testing'
import { mergePolicy, checkManifest, resolveAgent, bossAsParent, decideSpawn, decideTool } from '../hooks/policy.ts'
import type { PluginSource } from '../hooks/policy.ts'

// A throwaway plugin: a manifest only, and nothing about it in the central policy.
const CENTRAL = JSON.stringify({
  version: 10,
  main: { model: 'opus', effort: 'medium', max_concurrent: 2, may_spawn: ['scope'], spawns: ['Explore'] },
  agents: { 'boss:planner': { role: 'scope' } },
})
const TOY = {
  leads: ['toy:lead'],
  capabilities: { toys: { lead: 'toy:lead', skills: ['toy:play'], when: 'toys' } },
  agents: {
    'toy:lead': { role: 'coordinator' },
    'toy:maker': { role: 'worker', model: 'haiku', write: ['context/toy/**'] },
  },
}
const src = (m: unknown, enabled = true): PluginSource => ({ name: 'toy', enabled, text: typeof m === 'string' ? m : JSON.stringify(m) })

test('a manifest adds leads, capabilities and agents; central entry > manifest > role default', () => {
  const { policy, problems } = mergePolicy(CENTRAL, [src(TOY)])
  expect(problems).toEqual({})
  expect(policy.main.spawns).toEqual(['Explore', 'toy:lead'])
  expect(policy.capabilities.toys?.lead).toBe('toy:lead')
  expect(resolveAgent(policy, 'toy:maker')).toMatchObject({ role: 'worker', model: 'haiku', effort: 'low', write: ['context/toy/**'] })
  const central = JSON.stringify({ ...JSON.parse(CENTRAL), agents: { 'toy:maker': { model: 'opus', max_model: 'opus', write: ['/abs/**'] } }, capabilities: { toys: { lead: 'boss:planner' } } })
  const over = mergePolicy(central, [src(TOY)]).policy
  expect(resolveAgent(over, 'toy:maker')).toMatchObject({ model: 'opus', max_model: 'opus', write: ['/abs/**'] })
  expect(over.capabilities.toys?.lead).toBe('boss:planner')
})

test('a manifest cannot raise its own rights: each refusal names the plugin and the field', () => {
  const agent = (id: string, spec: object) => ({ agents: { [id]: { role: 'worker', ...spec } } })
  const bad: [object, string][] = [
    [agent('boss:x', {}), 'agents.boss:x'],
    [agent('toy:a', { role: 'scope' }), 'agents.toy:a.role'],
    [agent('toy:a', { role: 'boss' }), 'agents.toy:a.role'],
    [agent('toy:a', { model: 'opus' }), 'agents.toy:a.model'],
    [agent('toy:a', { max_model: 'fable' }), 'agents.toy:a.max_model'],
    [agent('toy:a', { effort: 'max' }), 'agents.toy:a.effort'],
    [agent('toy:a', { timeout_min: 9999 }), 'agents.toy:a.timeout_min'],
    [agent('toy:a', { timeout_min: 0 }), 'agents.toy:a.timeout_min'],
    [agent('toy:a', { timeout_min: 0.5 }), 'agents.toy:a.timeout_min'],
    [agent('toy:a', { max_concurrent: 0 }), 'agents.toy:a.max_concurrent'],
    [agent('toy:a', { role: 'checker', tools_deny: ['Edit'] }), 'agents.toy:a.tools_deny'],
    [agent('toy:a', { spawns: ['boss:planner'] }), 'agents.toy:a.spawns'],
    [agent('toy:a', { may_spawn: ['scope'] }), 'agents.toy:a.may_spawn'],
    [{ leads: ['Explore'] }, 'leads'],
    [{ leads: ['toy:ghost'] }, 'leads'],
    [{ capabilities: { x: { lead: 'boss:planner' } } }, 'capabilities.x.lead'],
    [{ budgets: { workflow_usd: 999 } }, 'budgets'],
    [{ retry: {} }, 'retry'],
    [{ prices: {} }, 'prices'],
    [{ main: {} }, 'main'],
    [{ roles: {} }, 'roles'],
    [{ checkers: ['toy:a'] }, 'checkers'],
    [{ plugin_grants: {} }, 'plugin_grants'],
  ]
  for (const w of ['/etc/**', '~/x', 'context/../plugins/**', './plugins/**', 'plugins/**', 'Plugins/toy/**', '.claude/**', '**', 'p*/**', 'context/**', 'context/*.json', 'context/Policy.json', 'context//policy.json',
    'context/registry.json', 'context/p**/son', 'context/**/x', '.claude-plugin/**', '.git/**', '.github/**', 'memory/**', 'memory/*/x', 'memory/events/**', 'memory/kpi/x.json', 'memory/failures.jsonl',
    'memory/workflows/**', 'memory/workflows/*/a', 'memory/Events/**', 'pluginſ/**', 'context/p/ſ/**', 'context/p/***', 'context/*/a*a*/*/b?', 'context/x/**/a/**/b/**']) {
    bad.push([agent('toy:a', { write: [w] }), 'agents.toy:a.write'])
  }
  for (const [manifest, field] of bad) {
    const got = checkManifest('toy', JSON.stringify(manifest), CENTRAL)
    expect(JSON.stringify(manifest) + ('error' in got ? got.error : 'accepted')).toContain(`plugin toy: ${field} `)
  }
  for (const w of ['context/*/library/**', 'context/.runtime/**', 'context/*/**', 'memory/resume/**', 'memory/workflows/{workflow}/**']) {
    expect('manifest' in checkManifest('toy', JSON.stringify(agent('toy:a', { write: [w] })), CENTRAL)).toBe(true)
  }
  const granted = JSON.stringify({ ...JSON.parse(CENTRAL), plugin_grants: { toy: ['boss:planner'] } })
  expect('manifest' in checkManifest('toy', JSON.stringify({ capabilities: { x: { lead: 'boss:planner' } } }), granted)).toBe(true)
})

test('a dot or double slash in a path does not reach a file the glob does not name', () => {
  const a = resolveAgent(mergePolicy(CENTRAL, [src({ agents: { 'toy:a': { role: 'worker', write: ['context/*/policy.json'] } } })]).policy, 'toy:a')
  const deny = (path: string) => decideTool({ agent: a, tool: 'Write', path, root: '/r', cancelled: false, now: 0 }).deny?.rule
  expect(deny('/r/context/p/policy.json')).toBeUndefined()
  expect(deny('/r/context/./policy.json')).toBe('write-path')
  expect(deny('/r/context/.//./policy.json')).toBe('write-path')
})

test('a bad manifest keeps the last good one; with none, the plugin may not write or spawn', () => {
  const good = new Map<string, string>()
  mergePolicy(CENTRAL, [src(TOY)], good)
  for (const broken of [src('{ nope'), { name: 'toy', enabled: true, broken: 'cannot be read' }, { name: 'toy', enabled: true }]) {
    const kept = mergePolicy(CENTRAL, [broken], good)
    expect(kept.problems.toy).toContain('plugin toy: factory.json')
    expect(resolveAgent(kept.policy, 'toy:maker').write).toEqual(['context/toy/**'])
    expect(kept.policy.main.spawns).toContain('toy:lead')
  }
  const none = mergePolicy(CENTRAL, [src('{ nope')]).policy
  for (const type of ['toy:lead', 'toy:maker', 'toy:other']) {
    const a = resolveAgent(none, type)
    expect(a).toMatchObject({ write: [], spawns: [], may_spawn: [] })
    expect(decideTool({ agent: a, tool: 'Write', path: '/r/context/x.md', root: '/r', cancelled: false, now: 0 }).deny?.rule).toBe('write-path')
    expect(decideTool({ agent: a, tool: 'Bash', root: '/r', cancelled: false, now: 0 }).deny?.rule).toBe('tool')
    expect('deny' in decideSpawn(none, { child: 'toy:maker', parent: a, parentDepth: 1, runningChildren: 0, attempt: 1 })).toBe(true)
  }
  expect('deny' in decideSpawn(none, { child: 'toy:lead', parent: bossAsParent(none), parentDepth: 0, runningChildren: 0, attempt: 1 })).toBe(true)
  const spawn = decideSpawn(none, { child: 'toy:maker', parent: { ...bossAsParent(none), spawns: ['toy:maker'] }, parentDepth: 0, runningChildren: 0, attempt: 1 })
  expect('deny' in spawn && spawn.deny.reason).toContain('plugin toy: factory.json does not parse')
  // not enabled: no rights either; no manifest at all: the default role
  expect(resolveAgent(mergePolicy(CENTRAL, [src(TOY, false)]).policy, 'toy:maker').write).toEqual([])
  expect(resolveAgent(mergePolicy(CENTRAL, [{ name: 'toy', enabled: true }]).policy, 'toy:maker').write).toContain('context/*/**')
})

test('nothing in a manifest leaves the central policy unenforced', () => {
  const deep = '['.repeat(200000) + ']'.repeat(200000)
  const hostile = ['{"capabilities":{"x":{"lead":{"toString":1}}}}', `{"capabilities":{"x":{"lead":${deep}}}}`, `{"agents":{"toy:a":{"role":"worker","_x":${deep}}}}`, `{"capabilities":{"x":{"when":${deep},"skills":[${deep}]}}}`, `{"agents":{"toy:a":{"role":${deep}}}}`, '{"agents":{"toy:a":{"role":"worker","model":{"toString":1}}}}']
  for (const text of hostile) {
    const { policy } = mergePolicy(CENTRAL, [src(text)])
    expect(policy.main.spawns).toContain('Explore')
    expect(resolveAgent(policy, 'boss:planner').role).toBe('scope')
  }
  // even a throw inside one plugin's merge only blocks that plugin
  const thrown = mergePolicy(CENTRAL, [{ name: 'toy', enabled: true, get text(): string { throw new Error('boom') } }])
  expect(thrown.policy.blocked?.toy).toContain('boom')
  expect(thrown.problems.toy).toContain('plugin toy')
})

test('one capability name in two plugins goes to neither; central and boss win', () => {
  const cap = (name: string): PluginSource => ({ name, enabled: true, text: JSON.stringify({ capabilities: { same: { when: name } } }) })
  const both = mergePolicy(CENTRAL, [cap('a'), cap('b')])
  expect(both.policy.capabilities.same).toBeUndefined()
  for (const n of ['a', 'b']) expect(both.problems[n]).toContain('declared by a and b')
  expect(mergePolicy(CENTRAL, [cap('a'), cap('boss')]).policy.capabilities.same?.when).toBe('boss')
  const central = JSON.stringify({ ...JSON.parse(CENTRAL), capabilities: { same: { when: 'central' } } })
  const won = mergePolicy(central, [cap('a'), cap('b')])
  expect(won.policy.capabilities.same?.when).toBe('central')
  expect(won.problems).toEqual({})
})

test('a problem text is cut, so a manifest cannot flood the boss context', () => {
  const { policy, problems } = mergePolicy(CENTRAL, [src({ ['k'.repeat(5000)]: 1 })])
  expect(problems.toy).toHaveLength(300)
  expect(policy.blocked?.toy).toHaveLength(300)
})

test('the default worker may write below a context folder, not the top-level files', () => {
  const a = resolveAgent(mergePolicy(CENTRAL, []).policy, 'some:worker')
  const deny = (path: string) => decideTool({ agent: a, tool: 'Write', path, root: '/r', cancelled: false, now: 0 }).deny?.rule
  for (const ok of ['context/.runtime/x.md', 'context/p/state.md', 'context/p/epic/e/t.md']) expect(deny(`/r/${ok}`)).toBeUndefined()
  for (const no of ['context/policy.json', 'context/registry.json', 'context/./policy.json', 'context/x/../policy.json', 'context/policy.json/.', 'context/registry.json/.', 'context/policy.json/', 'context/policy.json/./.']) expect(deny(`/r/${no}`)).toBe('write-path')
})

function engine(on, manifest: string, fail = { read: false }) {
  let n = 0
  const disk: Record<string, string> = {
    'context/policy.json': CENTRAL,
    '.claude-plugin/marketplace.json': JSON.stringify({ plugins: [{ name: 'toy', source: './plugins/toy', description: 'makes toys' }] }),
    '.claude/settings.json': JSON.stringify({ enabledPlugins: { 'toy@hq': true } }),
    'plugins/toy/factory.json': manifest,
  }
  const files: Record<string, string> = {}
  const onDisk = (path: string) => Object.entries(disk).find(([k]) => path.endsWith(k))?.[1]
  on('fs.exists', (_, e) => ({ value: onDisk(String(e.path ?? e)) !== undefined }))
  on('fs.read', (_, e) => {
    if (fail.read && String(e.path ?? e).endsWith('context/policy.json')) throw new Error('EACCES')
    return { value: onDisk(String(e.path ?? e)) ?? files[String(e.path ?? e)] ?? '' }
  })
  on('fs.write', (_, e) => {
    files[String(e.path)] = String(e.text)
    return { value: undefined }
  })
  on('fs.list', () => ({ value: [] }))
  on('store.set', () => ({ value: undefined }))
  on('store.get', () => ({ value: undefined }))
  on('agent.spawn', (_, e) => ({ model: e.model ?? 'claude-sonnet-5-5', agentId: `a${++n}` }))
  on('tool.call', () => ({ result: 'ran' }))
}

const write = ($, agentId: string, file_path: string) => $.tool.call({ tool: 'Write', file_path, content: 'x', agentId }).catch((err) => ({ deny: String(err) }))

test('manifest only, no central edit: boss spawns the lead, the lead its worker, outside writes refused', async ($, on) => {
  engine(on, JSON.stringify(TOY))
  const lead = await $.agent.spawn({ subagentType: 'toy:lead', prompt: 'goal: x', description: 'l' })
  expect(lead).toMatchObject({ agentId: 'a1' })
  const maker = await $.agent.spawn({ subagentType: 'toy:maker', prompt: 'goal: y', description: 'm', parentAgentId: lead.agentId })
  expect(maker).toMatchObject({ model: 'haiku' })
  expect(JSON.stringify(await write($, maker.agentId, '/context/toy/a.md'))).toContain('ran')
  expect(JSON.stringify(await write($, maker.agentId, '/context/other/a.md'))).toContain('may write only')
  const catalog = JSON.stringify(await $.tool.call({ tool: 'mcp__boss__catalog' }))
  expect(catalog).toContain('makes toys')
  expect(catalog).toContain('leads: toy:lead')
  expect(catalog).toContain('capabilities: toys')
})

test('a broken manifest never stops the boss: the catalog names it and its agents get nothing', async ($, on) => {
  engine(on, '{ nope')
  expect(JSON.stringify(await $.agent.spawn({ subagentType: 'toy:lead', prompt: 'goal: x', description: 'l' }))).toContain('toy:lead is not started: plugin toy: factory.json does not parse')
  expect(await $.agent.spawn({ subagentType: 'boss:planner', prompt: 'goal: x', description: 'p' })).toMatchObject({ agentId: 'a1' })
  expect(JSON.stringify(await $.tool.call({ tool: 'mcp__boss__catalog' }))).toContain('PROBLEM: plugin toy: factory.json does not parse')
})

test('a failed policy read keeps the last good policy', async ($, on) => {
  const fail = { read: false }
  engine(on, JSON.stringify(TOY), fail)
  on('session.id', () => ({ value: 's1' }))
  for (const ev of ['tool.register', 'command.register', 'clock.every', 'ui.toast']) on(ev as any, () => ({ value: undefined }))
  on('session.start', (_, e) => e)
  const start = () => $.session.start({ source: 'startup', cwd: '/repo' } as any)
  await start()
  fail.read = true
  await start()
  expect(JSON.stringify(await $.agent.spawn({ subagentType: 'toy:maker', prompt: 'goal: x', description: 'm' }))).toContain('may not spawn')
})

test('a first read that fails is read again on the next call', async ($, on) => {
  const fail = { read: true }
  engine(on, JSON.stringify(TOY), fail)
  await $.agent.spawn({ subagentType: 'toy:maker', prompt: 'goal: x', description: 'm' })
  fail.read = false
  expect(JSON.stringify(await $.agent.spawn({ subagentType: 'toy:maker', prompt: 'goal: x', description: 'm' }))).toContain('may not spawn')
})

test('a resume of a blocked plugin agent is refused', async ($, on) => {
  engine(on, '{ nope')
  const r = await $.agent.spawn({ subagentType: 'toy:lead', prompt: 'go on', description: 'l', resume: { agentId: 'a9' } } as any)
  expect(JSON.stringify(r)).toContain('toy:lead is not resumed: plugin toy')
})
