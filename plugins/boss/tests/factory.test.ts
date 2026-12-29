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
  for (const w of ['/etc/**', '~/x', 'context/../plugins/**', './plugins/**', 'plugins/**', 'Plugins/toy/**', '.claude/**', '**', 'p*/**', 'context/**', 'context/*.json', 'context/Policy.json', 'context//policy.json']) {
    bad.push([agent('toy:a', { write: [w] }), 'agents.toy:a.write'])
  }
  for (const [manifest, field] of bad) {
    const got = checkManifest('toy', JSON.stringify(manifest), CENTRAL)
    expect(JSON.stringify(manifest) + ('error' in got ? got.error : 'accepted')).toContain(`plugin toy: ${field} `)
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
  // not enabled: no rights either; no manifest at all: the default role
  expect(resolveAgent(mergePolicy(CENTRAL, [src(TOY, false)]).policy, 'toy:maker').write).toEqual([])
  expect(resolveAgent(mergePolicy(CENTRAL, [{ name: 'toy', enabled: true }]).policy, 'toy:maker').write).toContain('context/**')
})

function engine(on, manifest: string) {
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
  on('fs.read', (_, e) => ({ value: onDisk(String(e.path ?? e)) ?? files[String(e.path ?? e)] ?? '' }))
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
  expect(JSON.stringify(await $.agent.spawn({ subagentType: 'toy:lead', prompt: 'goal: x', description: 'l' }))).toContain('may not spawn')
  expect(await $.agent.spawn({ subagentType: 'boss:planner', prompt: 'goal: x', description: 'p' })).toMatchObject({ agentId: 'a1' })
  expect(JSON.stringify(await $.tool.call({ tool: 'mcp__boss__catalog' }))).toContain('PROBLEM: plugin toy: factory.json does not parse')
})
