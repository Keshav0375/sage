import { expect, test } from 'claude-code/testing'
import { mergePolicy, checkManifest, resolveAgent, bossAsParent, decideSpawn } from '../hooks/policy.ts'
import type { PluginSource, Policy, Resolved, SpawnInput } from '../hooks/policy.ts'
import { nearLimits } from '../hooks/observe.ts'

const BASE = {
  version: 10,
  main: { model: 'opus', effort: 'medium', max_concurrent: 2, may_spawn: ['scope'], spawns: ['Explore'] },
  agents: { 'boss:executor': { role: 'scope' }, 'boss:coordinator': { role: 'coordinator' }, 'builder:runner': { role: 'worker' }, 'builder:verifier': { role: 'checker' }, Explore: { role: 'worker', model: 'haiku' } },
  budgets: { worker_usd: 3, max_depth: 5 },
  retry: { max_attempts: 3, escalate: ['haiku', 'sonnet'] },
  prices: { haiku: { input: 12 }, sonnet: { input: 12 }, opus: { input: 12 } },
}
const PROFILE = { worker_usd: 25, worker_warn_usd: 10, max_depth: 15, max_attempts: 10, main_max_concurrent: 10, escalate: false }
const WITH_SDE = { ...BASE, agents: { ...BASE.agents, 'sde:reviewer': { role: 'coordinator', model: 'opus', max_model: 'opus' } }, profiles: { sde: PROFILE } }
const SDE = {
  leads: ['sde:reviewer', 'sde:tester'],
  agents: {
    'sde:reviewer': { role: 'coordinator', write: ['.epic/finadvisor/**'] },
    'sde:tester': { role: 'checker', model: 'haiku' },
  },
}
const src = (name: string, m: unknown): PluginSource => ({ name, enabled: true, text: JSON.stringify(m) })
const BUILDER = src('builder', { agents: { 'builder:fetcher': { role: 'worker' } } })
const before = mergePolicy(JSON.stringify(BASE), [BUILDER]).policy
const after = mergePolicy(JSON.stringify(WITH_SDE), [BUILDER, src('sde', SDE)]).policy
const spawn = (child: string, more: Partial<SpawnInput> = {}) => decideSpawn(after, { child, parent: bossAsParent(after), parentDepth: 0, runningChildren: 0, attempt: 1, ...more })
const rule = (d: ReturnType<typeof decideSpawn>) => ('deny' in d ? d.deny.rule : 'allowed')

test('a profile gives its plugin its own depth, attempts, main concurrency and retry model', () => {
  expect(spawn('sde:reviewer')).toMatchObject({ model: 'opus' })
  expect(spawn('sde:tester', { attempt: 4 })).toMatchObject({ model: 'haiku', escalated: true })
  expect(rule(spawn('sde:tester', { attempt: 10 }))).toBe('allowed')
  expect(rule(spawn('sde:tester', { attempt: 11 }))).toBe('retry-limit')
  expect(rule(spawn('sde:tester', { parentDepth: 14 }))).toBe('allowed')
  expect(rule(spawn('sde:tester', { parentDepth: 15 }))).toBe('depth')
  expect(rule(spawn('sde:tester', { runningChildren: 9 }))).toBe('allowed')
  expect(rule(spawn('sde:tester', { runningChildren: 10 }))).toBe('concurrency')
  // a parent that is not the main chat keeps its own limit
  expect(rule(spawn('sde:tester', { parent: resolveAgent(after, 'sde:reviewer'), runningChildren: 4 }))).toBe('concurrency')
  // a boss workflow keeps its caps
  expect(rule(spawn('sde:tester', { workflow: { status: 'active', workers: 0, usd: 999 } }))).toBe('budget')
})

test('the resolved rights and spawn decisions of every other agent type are the same as before', () => {
  const types = [...new Set([...Object.keys(before.agents), 'some:unknown', 'general-purpose'])]
  const decisions = (p: Policy) => {
    const parents: Resolved[] = [bossAsParent(p), ...types.map((t) => resolveAgent(p, t))]
    return parents.flatMap((parent) => types.flatMap((child) => [0, 1, 4, 5, 6].flatMap((n) => [1, 2, 3, 4].map((attempt) => {
      const d = decideSpawn(p, { child, parent, parentDepth: n, runningChildren: n, attempt })
      return 'deny' in d ? `${parent.type}>${child} ${d.deny.rule}` : `${parent.type}>${child} ${JSON.stringify(d)}`
    }))))
  }
  expect(types.map((t) => resolveAgent(after, t))).toEqual(types.map((t) => resolveAgent(before, t)))
  expect(decisions(after)).toEqual(decisions(before))
})

test('only the central policy holds profiles; a manifest may write .epic/<folder>/ and no way out of it', () => {
  const central = JSON.stringify(BASE)
  const own = (m: object) => checkManifest('sde', JSON.stringify(m), central)
  expect(own({ profiles: { sde: PROFILE } })).toEqual({ error: 'plugin sde: profiles may be set only in context/policy.json' })
  const writes = (w: string) => 'manifest' in own({ agents: { 'sde:a': { role: 'worker', write: [w] } } })
  for (const ok of ['.epic/finadvisor/x.md', '.epic/finadvisor/**']) expect(writes(ok)).toBe(true)
  for (const no of ['.epic/../context/policy.json', '.epic/**', '.epic/x.md', '.epic/**/x', '.epics/a/x.md']) expect([no, writes(no)]).toEqual([no, false])
})

test('a limit with `at` warns there, not at 80% of the cap', () => {
  const l = { limit: 'agent_usd' as const, subject: 'a', used: 9.9, cap: 25, at: 10 }
  const warned = new Set<string>()
  expect(nearLimits([l], warned)).toEqual([])
  expect(nearLimits([{ ...l, used: 10 }], warned).length).toBe(1)
})

test('an sde agent is warned at $10 and stopped at its own $25, not at the central $3', async ($, on) => {
  let n = 0
  const disk: Record<string, string> = {
    'context/policy.json': JSON.stringify(WITH_SDE),
    '.claude-plugin/marketplace.json': JSON.stringify({ plugins: [{ name: 'sde', source: './factory/sde' }] }),
    'factory/sde/factory.json': JSON.stringify(SDE),
  }
  const onDisk = (path: string) => Object.entries(disk).find(([k]) => path.endsWith(k))?.[1]
  on('fs.exists', (_, e) => ({ value: onDisk(String(e.path)) !== undefined }))
  on('fs.read', (_, e) => ({ value: onDisk(String(e.path)) ?? '' }))
  on('fs.write', () => ({ value: undefined }))
  on('fs.list', () => ({ value: [] }))
  on('store.set', () => ({ value: undefined }))
  on('store.get', () => ({ value: undefined }))
  on('agent.spawn', (_, e) => ({ model: e.model ?? 'claude-haiku-5-5', agentId: `a${++n}` }))
  on('tool.call', () => ({ result: 'ran' }))
  on('turn.step', async function* (_, e) {
    return { turnId: e.turnId, index: e.index, answer: '', toolUses: [], stopReason: 'end_turn', usage: { input_tokens: 900_000, output_tokens: 0 } } as any
  })
  await $.agent.spawn({ subagentType: 'sde:tester', prompt: 'goal: x', description: 't' })
  // one request is $10.80
  const step = async () => {
    for await (const _ of $.turn.step({ turnId: 't', index: 0, model: 'claude-haiku-5-5', messageCount: 1, agentId: 'a1' } as any)) void _
  }
  const read = async () => JSON.stringify(await $.tool.call({ tool: 'Read', file_path: '/x', agentId: 'a1' }).catch((err) => ({ deny: String(err) })))
  await step()
  expect(await read()).toContain('agent_usd is at 10.8 of 25')
  await step()
  expect(await read()).toContain('ran')
  await step()
  expect(await read()).toContain('Your budget ($25) is spent')
})
