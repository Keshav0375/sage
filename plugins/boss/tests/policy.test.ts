import { expect, test } from 'claude-code/testing'
import { parsePolicy, resolveAgent, bossAsParent, decideSpawn, decideTool, globMatch, parseBrief, briefGaps, escalate } from '../hooks/policy.ts'

const P = parsePolicy(JSON.stringify({
  version: 3,
  main: { model: 'opus', effort: 'medium', max_concurrent: 2, may_spawn: ['scope', 'coordinator'], spawns: ['Explore'] },
  roles: { worker: { model: 'sonnet', effort: 'low', timeout_min: 10, write: ['context/**', 'memory/workflows/{workflow}/**'] } },
  agents: {
    _doc: 'x',
    'boss:researcher': { role: 'coordinator', model: 'opus' },
    'boss:designer': { role: 'scope' },
    'boss:coordinator': { role: 'coordinator' },
    'researcher:web-scout': { role: 'worker', model: 'haiku', spawns: ['researcher:page-reader'] },
    'researcher:page-reader': { role: 'worker', model: 'haiku' },
    'researcher:skeptic': { role: 'checker' },
    'bad': { role: 'boss' },
  },
  checkers: ['researcher:skeptic'],
  budgets: { workflow_usd: 10, max_workers_per_workflow: 5, max_depth: 3 },
  retry: { max_attempts: 2, escalate: ['haiku', 'sonnet', 'opus'] },
}))

test('policy parses roles with defaults, drops _doc keys and boss agents', () => {
  expect(P.version).toBe(3)
  expect(P.agents.bad).toBeUndefined()
  expect(P.agents._doc).toBeUndefined()
  expect(P.roles.coordinator.tools_deny).toContain('Edit')
  expect(P.roles.worker.timeout_min).toBe(10)
  expect(parsePolicy('{}').main).toEqual({ model: 'opus', effort: 'medium', max_concurrent: 3, may_spawn: ['scope'], spawns: [] })
})

test('agents resolve against their role; unknown types become workers', () => {
  expect(resolveAgent(P, 'boss:researcher')).toMatchObject({ role: 'coordinator', model: 'opus', effort: 'medium', max_concurrent: 3 })
  expect(resolveAgent(P, 'researcher:web-scout')).toMatchObject({ role: 'worker', model: 'haiku', effort: 'low', max_concurrent: 1 })
  expect(resolveAgent(P, 'some:thing')).toMatchObject({ role: 'worker', model: 'sonnet' })
})

const boss = bossAsParent(P)
const coord = resolveAgent(P, 'boss:researcher')

test('boss spawns coordinators and listed types only', () => {
  expect(decideSpawn(P, { child: 'boss:researcher', parent: boss, parentDepth: 0, runningChildren: 0, attempt: 1 })).toMatchObject({ model: 'opus', effort: 'medium', role: 'coordinator', depth: 1 })
  expect(decideSpawn(P, { child: 'Explore', parent: boss, parentDepth: 0, runningChildren: 0, attempt: 1 })).toMatchObject({ role: 'worker' })
  const d = decideSpawn(P, { child: 'researcher:web-scout', parent: boss, parentDepth: 0, runningChildren: 0, attempt: 1 })
  expect('deny' in d && d.deny.rule).toBe('spawn-rule')
})

test('coordinators spawn workers and checkers; workers spawn only listed children', () => {
  expect(decideSpawn(P, { child: 'researcher:web-scout', parent: coord, parentDepth: 1, runningChildren: 0, attempt: 1 })).toMatchObject({ model: 'haiku', effort: 'low', deadlineMin: 10, depth: 2 })
  const scout = resolveAgent(P, 'researcher:web-scout')
  expect(decideSpawn(P, { child: 'researcher:page-reader', parent: scout, parentDepth: 2, runningChildren: 0, attempt: 1 })).toMatchObject({ depth: 3 })
  const d = decideSpawn(P, { child: 'researcher:skeptic', parent: scout, parentDepth: 2, runningChildren: 0, attempt: 1 })
  expect('deny' in d && d.deny.rule).toBe('spawn-rule')
})

test('caps: depth, concurrency, worker cap, budget, retry, cancel', () => {
  const scout = resolveAgent(P, 'researcher:web-scout')
  const deny = (x: ReturnType<typeof decideSpawn>) => ('deny' in x ? x.deny.rule : 'allowed')
  expect(deny(decideSpawn(P, { child: 'researcher:page-reader', parent: scout, parentDepth: 3, runningChildren: 0, attempt: 1 }))).toBe('depth')
  expect(deny(decideSpawn(P, { child: 'researcher:web-scout', parent: coord, parentDepth: 1, runningChildren: 3, attempt: 1 }))).toBe('concurrency')
  const wf = { status: 'active', workers: 5, usd: 1 }
  expect(deny(decideSpawn(P, { child: 'researcher:web-scout', parent: coord, parentDepth: 1, runningChildren: 0, attempt: 1, workflow: wf }))).toBe('worker-cap')
  expect(deny(decideSpawn(P, { child: 'researcher:web-scout', parent: coord, parentDepth: 1, runningChildren: 0, attempt: 1, workflow: { ...wf, workers: 0, usd: 10 } }))).toBe('budget')
  expect(deny(decideSpawn(P, { child: 'researcher:web-scout', parent: coord, parentDepth: 1, runningChildren: 0, attempt: 3 }))).toBe('retry-limit')
  expect(deny(decideSpawn(P, { child: 'researcher:web-scout', parent: coord, parentDepth: 1, runningChildren: 0, attempt: 1, workflow: { ...wf, status: 'cancelled' } }))).toBe('cancelled')
})

test('a retry climbs one model tier', () => {
  expect(decideSpawn(P, { child: 'researcher:web-scout', parent: coord, parentDepth: 1, runningChildren: 0, attempt: 2 })).toMatchObject({ model: 'sonnet', escalated: true })
  expect(escalate(P, 'opus')).toBe('opus')
  expect(escalate(P, 'claude-haiku-5-5')).toBe('sonnet')
})

test('globs: * inside a part, ** any depth, {workflow} expands', () => {
  expect(globMatch('context/**', 'context/finadvisor/library/a.md')).toBe(true)
  expect(globMatch('context/*/library/**', 'context/finadvisor/library/r4/a.md')).toBe(true)
  expect(globMatch('context/*/library/**', 'context/finadvisor/arch/a.md')).toBe(false)
  expect(globMatch('memory/workflows/{workflow}/**', 'memory/workflows/wf-1/reports/a.md', 'wf-1')).toBe(true)
  expect(globMatch('memory/workflows/{workflow}/**', 'memory/workflows/wf-2/reports/a.md', 'wf-1')).toBe(false)
  expect(globMatch('memory/workflows/{workflow}/**', 'memory/workflows/x/a.md', '')).toBe(false)
})

test('tool decisions: cancel, timeout, tool deny, write paths', () => {
  const base = { root: '/s', workflow: 'wf-1', cancelled: false, now: 1000 }
  expect(decideTool({ ...base, agent: coord, tool: 'Read' })).toEqual({})
  expect(decideTool({ ...base, agent: coord, tool: 'Edit' }).deny?.rule).toBe('tool')
  expect(decideTool({ ...base, agent: coord, tool: 'Bash' }).deny?.rule).toBe('tool')
  expect(decideTool({ ...base, agent: coord, tool: 'Write', path: '/s/memory/workflows/wf-1/brief-1.md' })).toEqual({})
  expect(decideTool({ ...base, agent: coord, tool: 'Write', path: '/s/context/finadvisor/arch/a.md' }).deny?.rule).toBe('write-path')
  const scout = resolveAgent(P, 'researcher:web-scout')
  expect(decideTool({ ...base, agent: scout, tool: 'Write', path: '/s/context/p/library/x.md' })).toEqual({})
  expect(decideTool({ ...base, agent: scout, tool: 'Write', path: '/s/context/../plugins/x.md' }).deny?.rule).toBe('write-path')
  expect(decideTool({ ...base, agent: scout, tool: 'Write', path: '/elsewhere/x.md' }).deny?.rule).toBe('write-path')
  expect(decideTool({ ...base, agent: scout, tool: 'Read', deadline: 999 })).toMatchObject({ timedOut: true })
  expect(decideTool({ ...base, cancelled: true, agent: scout, tool: 'Read' }).deny?.rule).toBe('cancelled')
})

test('the brief header gives workflow, step and attempt', () => {
  expect(parseBrief('workflow: wf-1   step: research   attempt: 2\nrole: x\ngoal: y')).toEqual({ workflow: 'wf-1', step: 'research', attempt: 2 })
  expect(parseBrief('workflow: wf-1\nstep: design')).toEqual({ workflow: 'wf-1', step: 'design' })
  expect(parseBrief('just do it')).toEqual({})
  expect(parseBrief('workflow: wf-1  step: s  attempt: 1\nmodel: haiku\neffort: low')).toEqual({ workflow: 'wf-1', step: 's', attempt: 1, model: 'haiku', effort: 'low' })
  expect(parseBrief('model: gpt-9\neffort: huge')).toEqual({})
})

test('a brief routes model and effort by task, never past max_model', () => {
  const Q = parsePolicy(JSON.stringify({
    roles: { worker: { model: 'sonnet', effort: 'low' }, coordinator: { model: 'opus' } },
    agents: { 'x:arch': { role: 'worker', max_model: 'opus' }, 'x:scout': { role: 'worker' } },
    retry: { escalate: ['haiku', 'sonnet'] },
  }))
  const coord = resolveAgent(Q, 'x:coord-unknown')
  const boss = bossAsParent(Q)
  const spawn = (child: string, want: object, attempt = 1) => decideSpawn(Q, { child, parent: { ...coord, may_spawn: ['worker'] }, parentDepth: 1, runningChildren: 0, attempt, want })
  expect(spawn('x:scout', { model: 'haiku', effort: 'medium' })).toMatchObject({ model: 'haiku', effort: 'medium' })
  expect(spawn('x:scout', { model: 'opus' })).toMatchObject({ model: 'sonnet' })
  expect(spawn('x:arch', { model: 'opus' })).toMatchObject({ model: 'opus' })
  expect(spawn('x:scout', { effort: 'max' })).toMatchObject({ effort: 'low' })
  expect(spawn('x:scout', {}, 2)).toMatchObject({ model: 'sonnet', escalated: true })
  expect(spawn('x:scout', { model: 'haiku' }, 2)).toMatchObject({ model: 'sonnet' })
  expect(boss.type).toBeDefined()
})

test('boss → scope → coordinator → worker → leaf; no level is skipped', () => {
  const at = (child: string, parent: ReturnType<typeof resolveAgent>, parentDepth: number) => decideSpawn({ ...P, budgets: { ...P.budgets, max_depth: 5 } }, { child, parent, parentDepth, runningChildren: 0, attempt: 1 })
  const scope = resolveAgent(P, 'boss:designer')
  const task = resolveAgent(P, 'boss:coordinator')
  expect(at('boss:designer', boss, 0)).toMatchObject({ role: 'scope', model: 'opus', depth: 1 })
  expect(at('boss:coordinator', scope, 1)).toMatchObject({ role: 'coordinator', model: 'sonnet', depth: 2 })
  expect(at('researcher:web-scout', task, 2)).toMatchObject({ role: 'worker', model: 'haiku', depth: 3 })
  expect(at('researcher:page-reader', resolveAgent(P, 'researcher:web-scout'), 3)).toMatchObject({ depth: 4 })
  const rule = (d: ReturnType<typeof decideSpawn>) => 'deny' in d && d.deny.rule
  expect(rule(at('researcher:web-scout', scope, 1))).toBe('spawn-rule')
  expect(rule(at('boss:designer', task, 2))).toBe('spawn-rule')
  expect(rule(at('boss:coordinator', task, 2))).toBe('spawn-rule')
})

test('a brief must carry model, effort, goal and done-when', () => {
  const need = ['model', 'effort', 'goal', 'done-when']
  const gaps = (prompt: string) => briefGaps(need, prompt, parseBrief(prompt))
  expect(gaps('do it')).toEqual(need)
  expect(gaps('model: haiku  effort: low\ngoal: x\ndone-when:\n- tests pass')).toEqual([])
  expect(gaps('model: gpt-9\neffort: low\ngoal:\ndone-when:\nreply: x')).toEqual(['model', 'goal', 'done-when'])
  const d = decideSpawn(P, { child: 'boss:designer', parent: boss, parentDepth: 0, runningChildren: 0, attempt: 1, gaps: ['goal'] })
  expect('deny' in d && d.deny.rule).toBe('brief')
})
