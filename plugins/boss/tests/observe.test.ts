import { expect, test } from 'claude-code/testing'
import { errorText, inputHash, loopStep, bashTargets, nearLimits, shortHash } from '../hooks/observe.ts'

const POLICY = JSON.stringify({
  version: 9,
  main: { model: 'opus', effort: 'medium', max_concurrent: 5, may_spawn: ['scope'], spawns: ['researcher:web-scout', 'researcher:skeptic', 'boss:reviewer', 'builder:security-reviewer'] },
  agents: {
    'researcher:web-scout': { role: 'worker', model: 'haiku', write: ['context/**'] },
    'researcher:skeptic': { role: 'checker' },
    'builder:security-reviewer': { role: 'checker' },
    'boss:reviewer': { role: 'scope' },
  },
  checkers: ['researcher:skeptic', 'builder:security-reviewer'],
  budgets: { worker_usd: 1, workflow_usd: 100, max_workers_per_workflow: 5 },
  prices: { haiku: { input: 1, output: 1 } },
})

// The engine beneath the plugin. `disk` is what files hold; a test changes it to play a tool that writes.
function engine(on, disk: Record<string, string> = {}) {
  let n = 0
  const files: Record<string, string> = {}
  const mtime: Record<string, number> = {}
  const onDisk = (p: string) => files[p] ?? Object.entries(disk).find(([k]) => p.endsWith(k))?.[1] ?? (p.endsWith('policy.json') ? POLICY : undefined)
  on('fs.exists', (_, e) => ({ value: onDisk(String(e.path)) !== undefined }))
  on('fs.read', (_, e) => ({ value: onDisk(String(e.path)) ?? '' }))
  on('fs.write', (_, e) => {
    files[String(e.path)] = String(e.text)
    return { value: undefined }
  })
  on('fs.stat', (_, e) => {
    const p = String(e.path)
    if (p === '/repo/dir') return { value: { kind: 'dir', size: 0, mtimeMs: 1, isLink: false } }
    if (files[p] === undefined) return { deny: 'ENOENT' }
    return { value: { kind: 'file', size: files[p].length, mtimeMs: mtime[p] ?? 1, isLink: false } }
  })
  on('fs.list', () => ({ value: [] }))
  on('store.set', () => ({ value: undefined }))
  on('store.get', () => ({ value: undefined }))
  on('session.cwd', () => ({ value: '/repo' }))
  on('agent.list', () => ({ value: [] }))
  on('agent.spawn', (_, e) => ({ model: e.model ?? 'claude-sonnet-5-5', agentId: `a${++n}` }))
  on('agent.report', (_, e) => ({ text: e.text }))
  on('session.end', () => ({ sessionId: 's1' }))
  on('session.id', () => ({ value: 's1' }))
  for (const ev of ['tool.register', 'command.register', 'clock.every', 'ui.toast']) on(ev as any, () => ({ value: undefined }))
  on('session.start', (_, e) => e)
  return { files, mtime }
}
const start = ($) => $.session.start({ source: 'startup', cwd: '/repo' } as any)

const trace = async ($, files: Record<string, string>) => {
  await $.session.end({ reason: 'other' } as any)
  return Object.entries(files).filter(([k]) => k.includes('/memory/events/')).flatMap(([, v]) => v.trim().split('\n').map((l) => JSON.parse(l)))
}
const ofType = (all: any[], type: string) => all.filter((e) => e.type === type)
const report = ($, agentId: string, subagentType: string, text: string, status = 'completed') =>
  $.agent.report({ agentId, subagentType, provider: { plugin: 'engine', tier: 'core' }, status: status as any, text })
const spawn = ($, subagentType: string, prompt = 'goal: x') => $.agent.spawn({ subagentType, prompt, description: 'd' })

function model(on, ask: string[] = [], fail?: string) {
  on('turn.step', async function* (_, e) {
    if (fail) throw new Error(fail)
    for (const [index, id] of ask.entries()) yield { kind: 'tool', index, id, name: 'Read' } as any
    return { turnId: e.turnId, index: e.index, answer: '', toolUses: [], stopReason: 'end_turn', usage: { input_tokens: 900_000, output_tokens: 0 } } as any
  })
}
const step = async ($, agentId: string, turnId = 't1') => {
  for await (const _ of $.turn.step({ turnId, index: 0, model: 'claude-haiku-5-5', messageCount: 1, agentId } as any)) void _
}

test('B1 B2 B3: spawn hashes, wait on the first request only, a call id and duration on each', async ($, on) => {
  const { files } = engine(on, { '/researcher/agents/web-scout.md': 'you scout' })
  model(on)
  await start($)
  await spawn($, 'researcher:web-scout', 'goal: y')
  await step($, 'a1')
  await step($, 'a1', 't2')
  const all = await trace($, files)
  expect(ofType(all, 'worker.started')[0].data).toMatchObject({ prompt_version: shortHash('you scout'), brief_hash: shortHash('goal: y') })
  const calls = ofType(all, 'model.called')
  expect(typeof calls[0].data.wait_ms).toBe('number')
  expect(calls[1].data.wait_ms).toBeUndefined()
  expect(typeof calls[0].data.duration_ms).toBe('number')
  expect(calls[0].data.call === calls[1].data.call).toBe(false)
})

test('B3: a failed model request is model.failed and the error goes on unchanged', async ($, on) => {
  const { files } = engine(on)
  model(on, [], 'overloaded token=abc123')
  await start($)
  await spawn($, 'researcher:web-scout')
  // the kit skips a test hook that throws, so the plugin sees the kit's own error for it
  const err = await step($, 'a1').catch((e) => String(e))
  expect(String(err)).toContain('turn.step')
  const failed = ofType(await trace($, files), 'model.failed')
  expect(failed.length).toBe(1)
  expect(failed[0].data.error).toContain('turn.step')
  expect(typeof failed[0].data.duration_ms).toBe('number')
})

test('B4: parallel tools keep their own model call; a failing and a throwing tool are recorded', async ($, on) => {
  const { files } = engine(on)
  let turn = 0
  on('turn.step', async function* (_, e) {
    const id = `u${++turn}`
    yield { kind: 'tool', index: 0, id, name: 'Read' } as any
    return { turnId: e.turnId, index: e.index, answer: '', toolUses: [], stopReason: 'tool_use', usage: null } as any
  })
  on('tool.call', async (_, e: any) => {
    if (e.file_path === '/boom') throw new Error('kaput password=hunter2')
    if (e.file_path === '/bad') return { isError: true, result: 'no such file password=hunter2', text: 'no such file password=hunter2' } as any
    return { result: 'ran' }
  })
  await start($)
  await spawn($, 'researcher:web-scout')
  await spawn($, 'researcher:web-scout')
  await step($, 'a1', 't1')
  await step($, 'a2', 't2')
  await Promise.all([
    $.tool.call({ tool: 'Read', file_path: '/ok', agentId: 'a2', tool_use_id: 'u2' } as any),
    $.tool.call({ tool: 'Read', file_path: '/bad', agentId: 'a1', tool_use_id: 'u1' } as any),
  ])
  await $.tool.call({ tool: 'Read', file_path: '/boom', agentId: 'a1' } as any).catch(() => {})
  const all = await trace($, files)
  const calls = ofType(all, 'model.called')
  const tools = ofType(all, 'tool.called')
  const by = (path: string) => tools.find((t) => t.data.path === path)!
  expect(by('/ok').data.call).toBe(calls.find((c) => c.agent === 'a2')!.data.call)
  expect(by('/bad').data.call).toBe(calls.find((c) => c.agent === 'a1')!.data.call)
  expect(by('/bad').data).toMatchObject({ ok: false, error: 'no such file password=[redacted]' })
  expect(typeof by('/ok').data.duration_ms).toBe('number')
  expect(by('/boom').data.ok).toBe(false)
  expect(by('/boom').data.error).toContain('tool.call')
  expect(ofType(all, 'hook.error')).toEqual([])
})

test('B4: redaction of keys, tokens and passwords, then 200 characters', () => {
  const secrets = ['sk-ant-abcdef123456', 'ghp_abcdefghij1234567890', 'AKIAABCDEFGHIJKL', 'hunter2', 's3cr3tvalue', 'p4ss']
  const text = errorText(new Error(`key sk-ant-abcdef123456 ghp_abcdefghij1234567890 AKIAABCDEFGHIJKL {"password": "hunter2"} Authorization: Bearer s3cr3tvalue https://u:p4ss@host`))
  for (const s of secrets) expect(text).not.toContain(s)
  expect(errorText('x'.repeat(500)).length).toBe(200)
  expect(errorText('plain failure in file a.ts')).toBe('plain failure in file a.ts')
})
