import { expect, test } from 'claude-code/testing'
import { briefLint, inputPaths } from '../hooks/briefs.ts'
import { computeKpis } from '../hooks/kpi.ts'
import { healthCard, cardText } from '../hooks/cards.ts'
import { makeEvent } from '../hooks/events.ts'
import { redactCut } from '../hooks/observe.ts'

const GOOD = `goal: the route answers 503
inputs:
- context/p/a.md: the criteria
output: context/p/out.md
done-when:
- \`npm test\` passes
`
const lint = (prompt: string, ctx: Partial<Parameters<typeof briefLint>[1]> = {}) => briefLint(prompt, { type: 'demo:editor', attempt: 1, ...ctx })
const refused = (prompt: string, ctx = {}) => lint(prompt, ctx).refuse.map((f) => f.rule)
const warned = (prompt: string, ctx = {}) => lint(prompt, ctx).warn.map((f) => f.rule)

test('a brief to the standard passes clean', () => {
  expect(lint(GOOD, { required: ['goal', 'done-when'] })).toEqual({ refuse: [], warn: [] })
})

test('refused: a missing required line, and a placeholder left in', () => {
  expect(refused('hello', { required: ['goal'] })).toEqual(['missing-line'])
  for (const left of ['- {path}', 'goal: {one sentence: the result, not the method}', 'budget: {usd} usd / {minutes} min']) {
    expect(refused(`${GOOD}${left}`)).toEqual(['placeholder'])
  }
  // the header is read at the top, past its first key too
  for (const header of ['workflow: w  step: {step id}', 'workflow: {workflow id}  step: {step id}  attempt: {1}']) expect(refused(`${header}\n${GOOD}`)).toEqual(['placeholder'])
  expect(refused(`${GOOD}- {path}: {what to take from it}`)).toEqual(['placeholder'])
  expect(refused(`${GOOD}model: {haiku | sonnet | opus — pick by the task: capped by the agent's max_model}`)).toEqual(['placeholder'])
  expect(lint(`${GOOD}- {path}`).refuse[0]!.message).toContain('If it is literal text, put it in backticks.')
})

test('literal braces and code start: at most a warning', () => {
  // a fence opens only at the start of a line
  for (const mid of ['say ``` here', 'a ~~~ b', '```inline``` code']) expect(refused(`${GOOD}${mid}\n- {path}`)).toEqual(['placeholder'])
  const fine = ['- {name}', 'reply: {verdict}', '~~~\n- {path}\n~~~', '```\ngoal: {check}\n```', 'code:\n\n    - {path}', '<p>\n{children}\n</p>', '- {id} is the path param', 'step: <step> as text', '- {имя}', 'a `{path}` left in', '{"a": 1}', '- {a,b}.ts', 'data: {}', '<inputs>']
  for (const text of fine) {
    expect(refused(`${GOOD}${text}`)).toEqual([])
    expect(refused(`${text}\n${GOOD}`)).toEqual([])
  }
  expect(warned(`${GOOD}- {name}`)).toEqual(['maybe-placeholder'])
  expect(warned(`workflow: <id>  step: build\n${GOOD}`)).toEqual(['maybe-placeholder'])
})

test('a saved prompt is redacted before it is cut: no half secret stays at the cut', () => {
  for (const at of [19_990, 39_990]) {
    for (const secret of ['sk-ant-abcdef1234567890abcdef', 'https://u:hunter2secret@host']) {
      const out = redactCut(`${'a '.repeat((at - 1) / 2)}${secret} ${'b '.repeat(30_000)}`)
      expect(out).not.toContain('sk-a')
      expect(out).not.toContain('hunter')
      expect(out.endsWith('[cut]')).toBe(true)
    }
  }
  expect(redactCut('short')).toBe('short')
})

test('the retry rule: attempt above 1 with no previous: line warns, and says how to fix it', () => {
  expect(warned(GOOD, { attempt: 2 })).toEqual(['retry-previous'])
  expect(lint(GOOD, { attempt: 2 }).warn[0]!.message).toContain('previous:')
  expect(warned(`previous: the test stayed red; mock the pool\n${GOOD}`, { attempt: 2 })).toEqual([])
  expect(warned(`previous:\n- the test stayed red\n${GOOD}`, { attempt: 2 })).toEqual([])
  expect(warned(`previous:\n${GOOD}`, { attempt: 2 })).toEqual(['retry-previous'])
  expect(warned(GOOD)).toEqual([])
})

test('warned: no output or inputs, a missing path, a vague or long check list, a long or pasted brief', () => {
  expect(warned('goal: x')).toEqual(['no-output', 'no-inputs'])
  expect(warned(GOOD, { missing: ['context/p/a.md'] })).toEqual(['missing-path'])
  expect(warned(`${GOOD}- the code works properly`)).toEqual(['vague-check'])
  for (const vague of ['works properly in all cases/scenarios', 'handles 2 cases properly']) expect(warned(`${GOOD}- ${vague}`)).toEqual(['vague-check'])
  for (const fine of ['errors are handled properly: `npm test` passes', 'p95 under 200 ms', '`npm test` passes', 'answers properly, p95 under 200 ms', 'docs/a.md is good']) expect(warned(`${GOOD}- ${fine}`)).toEqual([])
  expect(warned(`${GOOD}- a.ts\n- b.ts\n- c.ts\n- d.ts\n- e.ts\n- f.ts\n`)).toEqual(['too-many-checks'])
  expect(warned(`${GOOD}\n${'x'.repeat(6001)}`)).toEqual(['long-brief'])
  expect(warned(`${GOOD}\n\`\`\`\n${'line\n'.repeat(50)}\`\`\``)).toEqual(['pasted-text'])
  expect(warned(`${GOOD}\nUser: a\nAssistant: b\nUser: c`)).toEqual(['pasted-text'])
})

test('built-in agents are asked only for the required lines; input paths come from the inputs section', () => {
  for (const type of ['Explore', 'claude-code-guide', 'statusline-setup']) expect(briefLint('find {x}: {path}', { type, attempt: 2 })).toEqual({ refuse: [], warn: [] })
  expect(inputPaths('inputs:\n- `a/b.md`: why\n- docs/c.md#part\n- the chat\n- https://x.dev/y\noutput: d/e.md')).toEqual(['a/b.md', 'docs/c.md'])
  expect(inputPaths('inputs: src/a.ts, then more')).toEqual(['src/a.ts'])
})

const POLICY = JSON.stringify({
  version: 10,
  main: { max_concurrent: 5, may_spawn: ['scope', 'worker'], spawns: ['Explore'] },
  agents: { 'demo:editor': { role: 'worker' } },
  brief_required: ['goal'],
})

function engine(on) {
  let n = 0
  const files: Record<string, string> = {}
  const onDisk = (p: string) => files[p] ?? (p.endsWith('policy.json') ? POLICY : p.endsWith('context/p/a.md') ? 'a' : undefined)
  on('fs.exists', (_, e) => ({ value: onDisk(String(e.path)) !== undefined }))
  on('fs.read', (_, e) => ({ value: onDisk(String(e.path)) ?? '' }))
  on('fs.write', (_, e) => {
    files[String(e.path)] = String(e.text)
    return { value: undefined }
  })
  on('fs.list', () => ({ value: [] }))
  on('store.set', () => ({ value: undefined }))
  on('store.get', () => ({ value: undefined }))
  on('session.id', () => ({ value: 's1' }))
  on('session.end', () => ({ sessionId: 's1' }))
  on('agent.list', () => ({ value: [] }))
  on('agent.spawn', (_, e) => ({ model: e.model ?? 'sonnet', agentId: `a${++n}` }))
  on('tool.call', () => ({ result: 'ran' }))
  for (const ev of ['tool.register', 'command.register', 'ui.toast', 'clock.every']) on(ev as any, () => ({ value: undefined }))
  on('session.start', (_, e) => e)
  return files
}

test('spawn: a placeholder is refused; a warned brief starts, is saved redacted, and the parent is told', async ($, on) => {
  const files = engine(on)
  await $.session.start({ source: 'startup', cwd: '/repo' } as any)
  const out = await $.tool.call({ tool: 'mcp__boss__workflow_start', goal: 'g', done_when: ['d'], steps: [{ id: 's' }] })
  const id = String(JSON.stringify(out).match(/wf-\d{8}-\d{4}-[0-9a-f]{4}/)?.[0])
  const spawn = (prompt: string) => $.agent.spawn({ subagentType: 'demo:editor', prompt, description: 'd' })
  expect(JSON.stringify(await spawn('goal: x\n- {path}'))).toContain('placeholder')
  expect(await spawn(`workflow: ${id}  step: s\ngoal: x password=hunter2\ninputs:\n- context/p/gone.md\n- context/p/a.md`)).toMatchObject({ agentId: 'a1' })
  const next = await $.tool.call({ tool: 'Read', file_path: '/repo/x' })
  expect(JSON.stringify(next)).toContain('missing-path: Input not found: context/p/gone.md.')
  expect(await spawn(`workflow: ${id}  step: s\n${GOOD}`)).toMatchObject({ agentId: 'a2' })
  await $.session.end({ reason: 'other' } as any)

  const saved = Object.entries(files).filter(([k]) => /\/workflows\/[^/]+\/briefs\//.test(k))
  expect(saved.map(([k]) => k.split(`/memory/workflows/${id}/`)[1])).toEqual(['briefs/a1.md', 'briefs/a2.md'])
  expect(saved[0]![1]).toContain('password=[redacted]')
  expect(saved[0]![1]).not.toContain('hunter2')
  const events = Object.entries(files).filter(([k]) => k.includes('/events/')).flatMap(([, v]) => v.trim().split('\n').map((l) => JSON.parse(l)))
  const started = events.filter((e) => e.type === 'worker.started')
  expect(started.map((e) => e.data.brief_warnings)).toEqual([{ count: 2, names: ['no-output', 'missing-path'] }, { count: 0, names: [] }])
  const note = events.filter((e) => e.type === 'brief.warned')
  expect(note.length).toBe(1)
  expect(note[0]).toMatchObject({ agent: 'a1', data: { count: 2, warnings: ['no-output', 'missing-path'] } })
})

test('KPIs: first-attempt success with and without warnings; lines from before the lint count in neither', () => {
  const ev = (type: Parameters<typeof makeEvent>[0], agent: string, data = {}) => makeEvent(type, 's1', new Date(), { agent, data })
  const started = (agent: string, names: string[], attempt = 1) => ev('worker.started', agent, { attempt, brief_warnings: { count: names.length, names } })
  const k = computeKpis([
    started('a', []), ev('worker.completed', 'a'),
    started('b', ['no-output']), ev('worker.failed', 'b', { reason: 'x' }),
    started('c', ['no-output', 'no-inputs']), ev('worker.time_out', 'c'), ev('worker.completed', 'c'),
    started('d', [], 2), ev('worker.completed', 'd'),
    ev('worker.started', 'old', { attempt: 1 }), ev('worker.completed', 'old'),
    started('running', []),
  ])
  expect(k.briefs).toEqual({ clean: { ok: 1, total: 1 }, warned: { ok: 0, total: 2 }, byWarning: { 'no-output': 2, 'no-inputs': 1 } })
  const card = cardText(healthCard(k))
  expect(card).toContain('first try, clean brief')
  expect(card).toContain('brief warning: no-output')
  const old = computeKpis([ev('worker.started', 'old'), ev('worker.completed', 'old')])
  expect(old.briefs.clean.total + old.briefs.warned.total).toBe(0)
  expect(cardText(healthCard(old))).not.toContain('first try')
})
