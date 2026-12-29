import { expect, test, mock } from 'claude-code/testing'
import { register } from '../hooks/register.tsx'
import { errorText, toolError, inputHash, loopStep, bashTargets, nearLimits, shortHash } from '../hooks/observe.ts'
import { replyVerdict, checkOutcome, parseLines } from '../hooks/events.ts'
import { computeKpis } from '../hooks/kpi.ts'
import { healthCard, cardText } from '../hooks/cards.ts'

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
function engine(on, disk: Record<string, string> = {}, timers = false) {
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
  const agents: { id: string; status: string }[] = []
  on('agent.list', () => ({ value: agents }))
  on('agent.spawn', (_, e) => {
    agents.push({ id: `a${++n}`, status: 'running' })
    return { model: e.model ?? 'claude-sonnet-5-5', agentId: `a${n}` }
  })
  on('agent.report', (_, e) => ({ text: e.text }))
  on('session.end', () => ({ sessionId: 's1' }))
  on('session.id', () => ({ value: 's1' }))
  for (const ev of ['tool.register', 'command.register', 'ui.toast', ...(timers ? [] : ['clock.every'])]) on(ev as any, () => ({ value: undefined }))
  on('session.start', (_, e) => e)
  return { files, mtime, agents }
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
    yield { kind: 'tool', index: 1, id: `${id}b`, name: 'Read' } as any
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
    $.tool.call({ tool: 'Read', file_path: '/two', agentId: 'a1', tool_use_id: 'u1b' } as any),
  ])
  await $.tool.call({ tool: 'Read', file_path: '/boom', agentId: 'a1' } as any).catch(() => {})
  const all = await trace($, files)
  const calls = ofType(all, 'model.called')
  const tools = ofType(all, 'tool.called')
  const by = (path: string) => tools.find((t) => t.data.path === path)!
  expect(by('/ok').data.call).toBe(calls.find((c) => c.agent === 'a2')!.data.call)
  expect(by('/bad').data.call).toBe(calls.find((c) => c.agent === 'a1')!.data.call)
  expect(by('/two').data.call).toBe(by('/bad').data.call)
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

const begin = async ($, steps = [{ id: 's' }, { id: 't' }]) => {
  const out = await $.tool.call({ tool: 'mcp__boss__workflow_start', goal: 'g', done_when: ['d'], steps })
  return String(JSON.stringify(out).match(/wf-\d{8}-\d{4}-[0-9a-f]{4}/)?.[0])
}

test('B5: a running agent writes worker.progress at each tick, a finished one does not', { options: { progress_seconds: 1 } }, async ($, on) => {
  const clock = mock.clock(on)
  const { files } = engine(on, {}, true)
  on('tool.call', () => ({ result: 'ran' }))
  await start($)
  await spawn($, 'researcher:web-scout')
  await $.tool.call({ tool: 'Read', file_path: '/x', agentId: 'a1' })
  await clock.advance(1000)
  await report($, 'a1', 'researcher:web-scout', 'DONE x')
  await clock.advance(1000)
  const ticks = ofType(await trace($, files), 'worker.progress')
  expect(ticks.length).toBe(1)
  expect(ticks[0].data).toMatchObject({ tools: 1, cost_usd: 0, cost_share: 0 })
  for (const k of ['elapsed_ms', 'idle_ms', 'time_share']) expect(typeof ticks[0].data[k]).toBe('number')
})

test('B6: workflow.step carries the share of finished steps', async ($, on) => {
  const { files } = engine(on)
  await start($)
  await begin($)
  await $.tool.call({ tool: 'mcp__boss__step', step: 's', status: 'skipped' })
  await $.tool.call({ tool: 'mcp__boss__step', step: 't', status: 'running' })
  expect(ofType(await trace($, files), 'workflow.step').map((e) => e.data.percent_done)).toEqual([50, 50])
})

test('B7: the third identical call in ten is one loop.detected, with no raw input', async ($, on) => {
  const { files } = engine(on)
  on('tool.call', () => ({ result: 'ran' }))
  await start($)
  for (let i = 0; i < 5; i++) await $.tool.call({ tool: 'Read', file_path: '/secret-name', tool_use_id: `u${i}` } as any)
  const loops = ofType(await trace($, files), 'loop.detected')
  expect(loops.length).toBe(1)
  expect(loops[0].data).toMatchObject({ tool: 'Read', count: 3 })
  expect(JSON.stringify(loops)).not.toContain('secret-name')
})

test('B7: the window is the last ten calls and the input hash ignores ids and key order', () => {
  const s = { recent: [] as string[], flagged: new Set<string>() }
  const seen = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'a', 'h', 'i', 'j', 'a'].map((k) => loopStep(s, k))
  expect(seen.every((x) => x === undefined)).toBe(true)
  expect(inputHash({ tool: 'Read', a: 1, b: 2, tool_use_id: 'x' })).toBe(inputHash({ tool: 'Read', b: 2, a: 1, agentId: 'y' }))
})

test('B8: Bash write targets', () => {
  const paths = (cmd: string) => bashTargets(cmd, '/w', '/home/k').map((t) => t.path)
  expect(paths('echo "a > b" > out.txt 2>&1')).toEqual(['/w/out.txt'])
  expect(paths('ls 2>/dev/null >>log; x | tee -a /t/one two')).toEqual(['/w/log', '/t/one', '/w/two'])
  expect(paths("sed -i '' 's/a/b/' f.ts && sed -i.bak -e 's/x/y/' g.ts; sed -n 1p h.ts")).toEqual(['/w/f.ts', '/w/g.ts'])
  expect(paths('cd sub && touch a.md ../b.md ~/c.md')).toEqual(['/w/sub/a.md', '/w/b.md', '/home/k/c.md'])
  expect(bashTargets('cp a b dir; mv x y', '/w')).toEqual([{ path: '/w/dir', sources: ['a', 'b'] }, { path: '/w/y', sources: ['x'] }])
  expect(paths("cat <<'EOF' > n.md\nx > y\nEOF\ntouch $F # > no")).toEqual(['/w/n.md'])
})

test('B8: a file changed by Bash is an artifact with provenance, flagged outside the write rule', { options: { sage_root: '/repo' } }, async ($, on) => {
  const { files, mtime } = engine(on, {})
  on('tool.call', (_, e: any) => {
    if (e.command?.startsWith('touch context')) mtime['/repo/context/in.md'] = 2
    files['/repo/context/in.md'] = 'new'
    files['/repo/out.md'] = 'new'
    files['/repo/dir/a'] = 'copied'
    mtime['/repo/same.md'] = 1
    return { result: 'ran' }
  })
  files['/repo/same.md'] = 'old'
  await start($)
  const id = await begin($)
  await spawn($, 'researcher:web-scout', `workflow: ${id}  step: s`)
  await $.tool.call({ tool: 'Bash', command: 'echo x > context/in.md; echo x > out.md; cp a dir; touch same.md never.md', agentId: 'a1' })
  const made = ofType(await trace($, files), 'artifact.created')
  expect(made.map((e) => [e.data.path, e.data.tool, e.data.outside_write_path])).toEqual([['context/in.md', 'Bash', undefined], ['out.md', 'Bash', true], ['dir/a', 'Bash', true]])
  expect(files[`/repo/memory/workflows/${id}/artifacts.jsonl`].trim().split('\n').length).toBe(3)
  // the Bash rows do not change who may verify a step
  await spawn($, 'researcher:skeptic', `workflow: ${id}  step: s`)
  await $.tool.call({ tool: 'Bash', command: 'touch context/in.md', agentId: 'a2' })
  await report($, 'a2', 'researcher:skeptic', 'PASS')
  const gate = await $.tool.call({ tool: 'mcp__boss__step', step: 's', status: 'done', artifacts: ['context/in.md'], verified_by: 'a2' })
  expect(JSON.stringify(gate)).toContain('s: done')
})

test('B9: one warning per limit at 80%, and the agent reads it with its next tool result', async ($, on) => {
  const { files } = engine(on)
  model(on)
  on('tool.call', () => ({ result: 'ran' }))
  await start($)
  const id = await begin($)
  for (let i = 0; i < 3; i++) await spawn($, 'researcher:web-scout', `workflow: ${id}  step: s`).then(() => report($, `a${i + 1}`, 'researcher:web-scout', 'DONE x'))
  await spawn($, 'researcher:web-scout', `workflow: ${id}  step: s`)
  await step($, 'a4', 't1')
  const r = await $.tool.call({ tool: 'Read', file_path: '/x', agentId: 'a4' })
  expect(JSON.stringify(r)).toContain('agent_usd')
  const again = await $.tool.call({ tool: 'Read', file_path: '/y', agentId: 'a4' })
  expect(JSON.stringify(again)).not.toContain('limit warning')
  await step($, 'a4', 't2')
  const limits = ofType(await trace($, files), 'limit.warning').map((e) => e.data.limit)
  expect(limits.filter((l) => l === 'agent_usd').length).toBe(1)
  expect(limits.filter((l) => l === 'workflow_agents').length).toBe(1)
  const warned = new Set<string>()
  const time = { limit: 'agent_time_min' as const, subject: 'a', used: 16, cap: 20 }
  expect(nearLimits([{ ...time, used: 15 }], warned)).toEqual([])
  expect(nearLimits([time], warned)).toEqual([time])
  expect(nearLimits([time], warned)).toEqual([])
})

test('B10: the verdict parser reads FAIL, RED, PASS and GREEN with punctuation and bold', () => {
  for (const t of ['FAIL. Closed 34 rows', 'FAIL', 'VERDICT FAILED', '**FAIL** compat', '**FAIL.** x', 'RED', 'VERDICT RED v.md', 'VERDICT: **RED**', '**VERDICT: FAIL**']) {
    expect([t, replyVerdict(t).kind, checkOutcome(t).outcome]).toEqual([t, 'failed', 'failed'])
  }
  for (const t of ['PASS', 'PASS. all met', '**PASS** standards', 'GREEN', 'VERDICT GREEN (was RED)', 'CLEAN']) {
    expect([t, replyVerdict(t).kind, checkOutcome(t).outcome]).toEqual([t, 'done', 'passed'])
  }
  for (const t of ['GAP x', 'HALT y', 'BLOCKED no access', 'CLAIMS\nWRONG x', 'I think it passed', 'FAIL-closed design holds']) expect([t, checkOutcome(t).outcome]).toEqual([t, 'blocked'])
  expect([replyVerdict('FAILED: x').kind, checkOutcome('FAILED: x').outcome]).toEqual(['failed', 'blocked'])
  expect(checkOutcome('BLOCK 2 path').outcome).toBe('failed')
  expect(checkOutcome('FINDINGS\n⚠️ a.ts:1 x').outcome).toBe('failed')
  expect(checkOutcome('FINDINGS\n- 💡 a.ts:1 x').outcome).toBe('passed')
  expect(checkOutcome('FAIL 3 defects').defects).toBe(3)
  expect(checkOutcome('FAIL').defects).toBeUndefined()
  expect(replyVerdict('DONE .runtime/a.md').detail).toBe('.runtime/a.md')
})

test('B10: a checker that says FAIL completed, the check failed, and it cannot verify the step', async ($, on) => {
  const { files } = engine(on)
  await start($)
  const id = await begin($)
  await spawn($, 'researcher:skeptic', `workflow: ${id}  step: s`)
  await spawn($, 'boss:reviewer', `workflow: ${id}  step: s`)
  await spawn($, 'researcher:skeptic', `workflow: ${id}  step: s`)
  await report($, 'a1', 'researcher:skeptic', 'FAIL. Closed 34 rows')
  await report($, 'a2', 'boss:reviewer', 'VERDICT GREEN v.md')
  await report($, 'a3', 'researcher:skeptic', 'partial', 'failed')
  const gate = await $.tool.call({ tool: 'mcp__boss__step', step: 's', status: 'done', artifacts: ['context/a.md'], verified_by: 'a1' })
  expect(JSON.stringify(gate)).toContain('reported FAILED or RED')
  const all = await trace($, files)
  expect(ofType(all, 'check.started').map((e) => e.data.checked_step)).toEqual(['s', 's', 's'])
  expect(ofType(all, 'check.failed')[0]).toMatchObject({ agent: 'a1', data: { verdict: 'FAIL', checked_step: 's' } })
  expect(ofType(all, 'check.passed')[0].agent).toBe('a2')
  expect(ofType(all, 'check.blocked')[0].agent).toBe('a3')
  expect(ofType(all, 'worker.completed').map((e) => e.agent)).toEqual(['a1', 'a2'])
  expect(ofType(all, 'worker.failed').map((e) => e.agent)).toEqual(['a3'])
  const memory = Object.entries(files).find(([k]) => k.endsWith('failures.jsonl'))![1].trim().split('\n').map((l) => JSON.parse(l).type)
  expect(memory).toEqual(['check.failed', 'worker.failed'])
})

test('B11: time, errors, loops, warnings and pass rate; an old log without the new fields still counts', () => {
  const lines = [
    ['model.called', { call: 'c1', duration_ms: 100 }], ['model.called', { duration_ms: 300 }], ['model.failed', { duration_ms: 500, error: 'x' }],
    ['tool.called', { tool: 'Read', ok: true, duration_ms: 10 }], ['tool.called', { tool: 'Bash', ok: false, duration_ms: 30 }],
    ['loop.detected', {}], ['limit.warning', {}], ['check.passed', {}], ['check.passed', {}], ['check.failed', {}], ['check.blocked', {}],
  ].map(([type, data]) => JSON.stringify({ v: 1, ts: '2026-12-29T00:00:00.000Z', type, session: 's', data })).join('\n')
  const k = computeKpis(parseLines(lines))
  expect(k.models).toEqual({ calls: 3, errors: 1, medianMs: 300, p95Ms: 500 })
  expect(k.tools).toEqual({ medianMs: 20, p95Ms: 30, errors: 1, errorsByTool: { Bash: 1 } })
  expect([k.loops, k.limitWarnings, k.checkPassRate]).toEqual([1, 1, 2 / 3])
  expect(cardText(healthCard(k))).toContain('67% · 2 passed · 1 failed · 1 blocked')
  const old = computeKpis(parseLines('{"v":1,"ts":"2026-01-01T00:00:00.000Z","type":"tool.called","session":"s","data":{"tool":"Read","ok":true}}\n{"v":1,"ts":"2026-01-01T00:00:00.000Z","type":"model.called","session":"s"}'))
  expect(old.toolCalls).toBe(1)
  expect(old.models.medianMs).toBeUndefined()
  expect(cardText(healthCard(old))).toContain('median –')
})

test('F1: a checker that could not finish is worker.failed and check.blocked, and cannot verify', async ($, on) => {
  const { files } = engine(on)
  await start($)
  const id = await begin($)
  await spawn($, 'researcher:skeptic', `workflow: ${id}  step: s`)
  await report($, 'a1', 'researcher:skeptic', 'FAILED no access to the sources')
  const gate = await $.tool.call({ tool: 'mcp__boss__step', step: 's', status: 'done', artifacts: ['context/a.md'], verified_by: 'a1' })
  expect(JSON.stringify(gate)).toContain('reported FAILED or RED')
  const all = await trace($, files)
  expect([ofType(all, 'worker.failed').length, ofType(all, 'check.blocked').length, ofType(all, 'check.failed').length]).toEqual([1, 1, 0])
})

test('F2: every secret shape is redacted', () => {
  // built from parts, so that secret scanners do not stop a commit
  const k = (...p: string[]) => p.join('')
  const v = k('Zq9', 'fakeValue', '0000')
  const rows: [string, string][] = [
    [k('sk', '-ant-', v), v], [k('sk', '_live_', v), v], [k('wh', 'sec_', v), v], [k('np', 'm_', v), v], [k('h', 'f_', v), v],
    [k('gh', 'p_', v), v], [k('github', '_pat_', v), v], [k('xo', 'xb-', v), v], [k('AK', 'IA', 'FAKEFAKEFAKE0000'), 'FAKEFAKE'], [k('AS', 'IA', 'FAKEFAKEFAKE0000'), 'FAKEFAKE'],
    [k('AI', 'za', v, v), v], [k('ey', 'J', v, '.', v, '.', v), v],
    [k('{\\"pass', 'word\\": \\"', v, '\\"}'), v], [k('{"pass', 'word": "', v, '"}'), v], [k('pass', 'word=', v), v],
    [k('curl -u admin:', v, ' http://h'), v], [k('mysql -u root -p', v, ' db'), v], [k('https://', v, '@github.com/o/r'), v],
    [k('postgres://u:a@', v, '@db:5432/x'), v], [k('Cook', 'ie: session=', v, '; b=', v), v], [k('Account', 'Key=', v, '==;Endpoint=x'), v],
    [k('https://h/b?se=1&si', 'g=', v), v], [k('-----BEGIN PGP PRIVATE', ' KEY BLOCK-----\n', v, '\n-----END PGP PRIVATE', ' KEY BLOCK-----'), v],
    [k('-----BEGIN RSA PRIVATE', ' KEY-----\n', v), v], [k('DB_PA', 'SS=', v), v], [k('docker login -u me -p ', v, ' r.io'), v], [k('sshpass -p ', v, ' ssh -p 22 h'), v], [k('sshpass -p', v, ' ssh h'), v], [k('Author', 'ization: Bearer ', v), v], [k('--to', 'ken ', v), v],
  ]
  for (const [text, secret] of rows) {
    const out = errorText(`failed: ${text}`)
    expect([text, out.includes(secret), out.includes('[redacted]')]).toEqual([text, false, true])
  }
  for (const plain of ['failed: passed 3, bypass=1', 'see https://host:8080/a@b', 'mysql -P 3306 -p db', 'mkdir -p /a/b', 'ssh -p 22 host', 'docker run -p 80:80 x', 'sshpass -e ssh -p 22 h']) expect(errorText(plain)).toBe(plain)
})

test('F4: a long error is cut before redaction, and no half secret shows at the edge', () => {
  const k = (...p: string[]) => p.join('')
  const head = k('-----BEGIN RSA PRIVATE', ' KEY-----\n', 'A'.repeat(900), '\n-----END RSA PRIVATE', ' KEY-----')
  const text = head + ' '.repeat(994 - head.length) + k('sk', '-', 'zzzzzzzzzzzzzzzz') + ' tail'
  expect(errorText(text)).not.toContain(k('sk', '-'))
  const t0 = Date.now()
  errorText('secret'.repeat(1_000_000))
  expect(Date.now() - t0 < 1000).toBe(true)
})

test('F3: a failed Bash or edit keeps no command output or file content', () => {
  expect(toolError('Bash', { isError: true, text: 'Exit code 2\nFILE CONTENT' })).toBe('exit code 2')
  expect(toolError('Bash', { result: { code: 1, stderr: 'cat: x: No such file\nFILE CONTENT', stdout: 'FILE CONTENT' } })).toBe('exit code 1: cat: x: No such file')
  expect(toolError('Bash', { isError: true, text: 'Permission to use Bash with command ls has been denied.' })).toBe('permission denied')
  for (const text of ["ls in '/nope-xyz' was blocked. For security, Claude Code may only list files in the allowed working directories", 'Claude requested permissions to read from /x, but you have not granted it yet.']) expect(toolError('Bash', { isError: true, text })).toBe('permission denied')
  expect(toolError('Bash', { isError: true, text: 'Exit code 1\ncat: Permission denied' })).toBe('exit code 1')
  expect(toolError('Bash', new TypeError('FILE CONTENT'))).toBe('TypeError')
  expect(toolError('Edit', { text: 'String to replace not found in file.\nString: FILE CONTENT' })).toBe('String to replace not found in file.\nString:')
  expect(toolError('Write', new Error('no. String: FILE CONTENT'))).toBe('no. String:')
  expect(toolError('Read', { text: 'no such file' })).toBe('no such file')
})

test('F7: the Bash description does not change the loop hash', () => {
  const call = { tool: 'Bash', command: 'ls' }
  expect(inputHash({ ...call, description: 'one' })).toBe(inputHash({ ...call, description: 'two' }))
  expect(inputHash({ tool: 'Agent', description: 'one' })).not.toBe(inputHash({ tool: 'Agent', description: 'two' }))
})

test('F8: cp -t and mv -t, and no artifacts under /tmp or /dev', () => {
  for (const c of ['cp -t dir a b', 'mv -t dir a b', 'cp -rtdir a b', 'cp --target-directory=dir a b', 'mv a b -t dir']) expect([c, bashTargets(c, '/w')]).toEqual([c, [{ path: '/w/dir', sources: ['a', 'b'] }]])
  expect(bashTargets('echo x > /tmp/a; touch /private/tmp/b /dev/c; cp x /tmp; cp -t /tmp/d x; cd /tmp && touch e', '/w')).toEqual([])
  expect(bashTargets('touch /tmpfiles/a', '/w').map((t) => t.path)).toEqual(['/tmpfiles/a'])
})

test('F6: no progress for an agent that stopped or is twice past its limit', { options: { progress_seconds: 60 } }, async ($, on) => {
  const clock = mock.clock(on)
  const policy = JSON.parse(POLICY)
  // 300 ms, in real time: the mod reads Date.now, which the mock clock does not move
  policy.agents['researcher:web-scout'].timeout_min = 0.005
  const { files, agents } = engine(on, { 'policy.json': JSON.stringify(policy) }, true)
  await start($)
  await spawn($, 'researcher:web-scout')
  await spawn($, 'researcher:web-scout')
  agents[1]!.status = 'killed'
  await clock.advance(60_000)
  await new Promise((r) => (globalThis as any).setTimeout(r, 700))
  await clock.advance(60_000)
  expect(ofType(await trace($, files), 'worker.progress').map((e) => e.agent)).toEqual(['a1'])
})

test('F6: session.end stops the progress timer', { options: { progress_seconds: 1 } }, async ($, on) => {
  const clock = mock.clock(on)
  const { files } = engine(on, {}, true)
  await start($)
  await spawn($, 'researcher:web-scout')
  await clock.advance(1000)
  expect(ofType(await trace($, files), 'worker.progress').length).toBe(1)
  await clock.advance(10_000)
  expect(ofType(await trace($, files), 'worker.progress').length).toBe(1)
})

// The turn.step hook called directly, so chunks, the return value and the error object are the test's own.
function turnStep() {
  const hooks: Record<string, any> = {}
  register(((ev: string, a: unknown, b: unknown) => {
    hooks[ev] ??= b ?? a
    return { catch() {} }
  }) as any, {} as any)
  return async () => {
    // only the session id is needed to write events; the rest of session.start fails on this $
    await hooks['session.start']({ session: { id: async () => 'direct' }, plugin: { root: '/p' } }, {}, async () => {}).catch(() => {})
    return hooks['turn.step']
  }
}
// a $ that keeps what is written; every other call fails
function recorder() {
  const written: string[] = []
  const no = async () => {
    throw new Error('no')
  }
  const $ = { fs: { read: no, exists: no, write: async (_: string, text: string) => void written.push(text) } }
  const logged = () => (written.at(-1) ?? '').trim().split('\n').filter(Boolean).map((l) => JSON.parse(l))
  return { $, logged }
}
const request = { turnId: 't', index: 0, model: 'm', messageCount: 1 }
const modelEvents = (all: any[]) => all.filter((e) => e.type.startsWith('model.')).map((e) => e.type)

test('F5: chunks and the return value pass through; an early stop is one model.failed', async () => {
  const hook = await turnStep()()
  const chunks = [{ kind: 'text', text: 'a' }, { kind: 'text', text: 'b' }]
  const answer = { stopReason: 'end_turn', usage: null }
  const next = async function* () {
    yield* chunks
    return answer
  }
  const whole = recorder()
  const it = hook(whole.$, request, next)
  expect((await it.next()).value === chunks[0]).toBe(true)
  expect((await it.next()).value === chunks[1]).toBe(true)
  const end = await it.next()
  expect([end.done, end.value === answer]).toEqual([true, true])
  const early = recorder()
  const cut = hook(early.$, request, next)
  await cut.next()
  await cut.return(undefined)
  // one line for the whole request, one for the stopped one
  expect(modelEvents(early.logged())).toEqual(['model.called', 'model.failed'])
})

test('F5: the same error object is thrown on', async () => {
  const boom = new Error('boom')
  const { $, logged } = recorder()
  const it = (await turnStep()())($, request, async function* () {
    throw boom
  })
  const err = await it.next().catch((e: unknown) => e)
  expect(err === boom).toBe(true)
  expect(modelEvents(logged()).at(-1)).toBe('model.failed')
})

test('F5: a logging failure breaks neither the request nor a tool call', async ($, on) => {
  const answer = {
    stopReason: 'end_turn',
    get usage(): never {
      throw new Error('log')
    },
  }
  const broken = {} as any
  const it = (await turnStep()())(broken, request, async function* () {
    return answer
  })
  expect((await it.next()).value === answer).toBe(true)
  on('fs.write', () => ({ deny: 'disk full' }))
  on('fs.read', () => ({ deny: 'disk full' }))
  on('fs.exists', () => ({ value: false }))
  on('session.id', () => ({ value: 's1' }))
  on('session.cwd', () => ({ value: '/repo' }))
  for (const ev of ['tool.register', 'command.register', 'clock.every', 'store.get', 'store.set', 'ui.toast']) on(ev as any, () => ({ value: undefined }))
  on('session.start', (_, e) => e)
  on('tool.call', () => ({ result: 'ran' }))
  await start($)
  expect(await $.tool.call({ tool: 'Read', file_path: '/x' } as any)).toMatchObject({ result: 'ran' })
})

test('F9: a verdict below the first line or after CLAIMS is read, and nothing is guessed', () => {
  const of = (t: string) => checkOutcome(t).outcome
  for (const t of ['CLAIMS FAIL', 'CLAIMS: **FAIL** (3 blocking)', 'Verdict: FAIL, on one point', 'CLAIMS\n\n**Verdict:** fail', 'Report: x.md\nVERDICT: FAIL', 'CLAIMS\nHOLDS a\nFAIL: 2 claims', 'CLAIMS\nFAIL one blocker: x', 'Verdict: RED', 'CLAIMS\n**Verdict:** red, two items', 'FINDINGS\nVerdict: FAIL']) expect([t, of(t)]).toEqual([t, 'failed'])
  for (const t of ['CLAIMS PASS', 'CLAIMS: **PASS**. No blocking item', 'CLAIMS\nVERDICT: PASS', 'Verdict: pass (docs only)', 'Verdict: GREEN', 'Verdict: PASS, 2 FAIL items closed', 'Verdict: PASS. No FAIL items remain.']) expect([t, of(t)]).toEqual([t, 'passed'])
  for (const t of ['CLAIMS\nWRONG x', 'CLAIMS\nFAIL: 0 blockers', 'CLAIMS\nFAIL none blocking', 'CLAIMS\nFAIL open question', 'CLAIMS VERDICT: met', 'CLAIMS\nPASS-fail ratio', 'a\nb\nc\nd\ne\nVerdict: FAIL', 'FAILED x\nVerdict: PASS', 'GAP\nVerdict: FAIL', 'Verdict: /path/verdict.md', 'Verdict: PASS/FAIL', 'VERDICT: PASS/FAIL', 'CLAIMS PASS/FAIL', 'Verdict: pass is not possible, FAIL', 'VERDICT PASS is not possible, FAIL', 'PASS/FAIL', '**PASS** / FAIL: see x', 'GREEN|RED']) expect([t, of(t)]).toEqual([t, 'blocked'])
})
