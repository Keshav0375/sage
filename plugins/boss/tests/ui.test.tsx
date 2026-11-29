import { expect, test } from 'claude-code/testing'

// /kpi draws real cards in the chat, in place of the command's output row, on every surface.
const ROOT = new URL('../../../', import.meta.url).pathname.replace(/\/$/, '')
const DAY = (() => { const d = new Date(); const p = (n: number) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}` })()
const ts = new Date().toISOString()
const ev = (type: string, f: Record<string, unknown> = {}) => JSON.stringify({ v: 1, ts, type, session: 's', ...f })
const EVENTS = [
  ev('workflow.started', { workflow: 'wf-1', role: 'boss', usd: 0.33, model: 'claude-opus-5-5', data: { goal: 'Research RAG eval sets' } }),
  ev('worker.started', { workflow: 'wf-1', agent: 'a1', agent_type: 'researcher:web-scout', role: 'worker', model: 'haiku' }),
  ev('worker.completed', { workflow: 'wf-1', agent: 'a1', agent_type: 'researcher:web-scout', role: 'worker', model: 'haiku', usd: 0.01, data: { duration_ms: 41000, tokens: 264000 } }),
  ev('worker.started', { workflow: 'wf-1', agent: 'a2', agent_type: 'researcher:paper-scout', role: 'worker', model: 'sonnet' }),
  ev('worker.failed', { workflow: 'wf-1', agent: 'a2', agent_type: 'researcher:paper-scout', role: 'worker', model: 'sonnet', usd: 0.17, data: { reason: 'no peer-reviewed QA set' } }),
  ev('worker.retry', { workflow: 'wf-1', data: { attempt: 2 } }),
  ev('worker.started', { workflow: 'wf-1', agent: 'a3', agent_type: 'researcher:skeptic', role: 'checker', model: 'sonnet' }),
  ev('worker.completed', { workflow: 'wf-1', agent: 'a3', agent_type: 'researcher:skeptic', role: 'checker', model: 'sonnet', usd: 0.09, data: { duration_ms: 63000, tokens: 82000 } }),
  ev('policy.denied', { data: { rule: 'spawn-rule' } }),
  ev('policy.denied', { data: { rule: 'write-path' } }),
  ev('workflow.step', { workflow: 'wf-1', step: 'research', role: 'boss', data: { status: 'done', verified_by: 'a3' } }),
].join('\n') + '\n'

function engine(on) {
  const files: Record<string, string> = { [`${ROOT}/memory/events/${DAY}/s.jsonl`]: EVENTS }
  const p = (e) => String(e?.path ?? e)
  on('fs.exists', (_, e) => ({ value: p(e) in files || Object.keys(files).some((k) => k.startsWith(p(e) + '/')) }))
  on('fs.read', (_, e) => ({ value: files[p(e)] ?? '' }))
  on('fs.write', (_, e) => { files[String(e.path)] = String(e.text); return { value: undefined } })
  on('fs.list', (_, e) => {
    const pre = p(e) + '/'
    const m = new Map()
    for (const k of Object.keys(files)) if (k.startsWith(pre)) { const [n, ...rest] = k.slice(pre.length).split('/'); m.set(n, rest.length ? 'dir' : 'file') }
    return { value: [...m].map(([name, kind]) => ({ name, kind })) }
  })
  for (const n of ['store.set', 'store.get', 'clock.every', 'ui.toast', 'tool.register']) on(n, () => ({ value: undefined }))
  on('session.id', () => ({ value: 's' }))
  on('command.register', () => ({ value: { command: 'kpi' } }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
}

for (const args of ['cost', 'all']) {
  test(`/kpi ${args} draws cards in the chat on every surface`, async ($, on) => {
    engine(on)
    await $.session.start({ cwd: ROOT, surface: 'terminal', isInteractive: true })
    const ran = await $.command.run({ command: 'kpi', args } as any)
    expect(JSON.stringify(ran)).toContain('Cost')
    for (const surface of ['terminal', 'desktop', 'vscode', 'mobile'] as const) {
      const ui = await $.ui.mount({ plugin: 'boss', surface, component: 'CommandOutput', requestId: `m-${args}`, props: { command: 'kpi', args, text: '', isErrored: false } } as any)
      expect((await ui.find({ type: 'Text', text: /Cost · \$0\.6/ }))?.text).toContain('Cost')
      if (args === 'all') expect((await ui.findAll({ type: 'Text', text: /Sage · overview|Workers · 3|Policy · 2 denied|Top failure reasons/ })).length).toBe(4)
      if (surface === 'terminal') console.log(`DRAWN_${args} ` + JSON.stringify(await ui.drawn()))
      await ui.unmount()
    }
  })
}
