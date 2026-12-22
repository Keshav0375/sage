import { expect, mock, test } from 'claude-code/testing'

const POLICY = JSON.stringify({ version: 1, main: { model: 'opus' }, agents: {}, checkers: [], budgets: { max_workers_per_workflow: 20 } })

function engine(on) {
  on('fs.exists', (_, e) => ({ value: String(e.path ?? e).endsWith('policy.json') }))
  on('fs.read', () => ({ value: POLICY }))
  on('fs.write', () => ({ value: undefined }))
  on('fs.list', () => ({ value: [] }))
  on('store.set', () => ({ value: undefined }))
  on('store.get', () => ({ value: undefined }))
  on('tool.call', () => ({ result: 'ran' }))
  on('session.id', () => ({ value: 's1' }))
  on('tool.register', () => ({ value: undefined }))
  on('command.register', () => ({ value: { command: 'sage-board' } }))
}

test('the kpi card draws a Boss Plugin header, the card and the live budget on every surface', async ($, on) => {
  engine(on)
  const clock = mock.clock(on)
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await $.tool.call({ tool: 'mcp__boss__kpi', card: 'cost', tool_use_id: 't1' } as never)
  await $.tool.call({ tool: 'mcp__plugin_researcher_exa__web_search_exa', query: 'x' } as never)
  await clock.advance(5_000)
  for (const surface of ['terminal', 'desktop', 'vscode', 'mobile'] as const) {
    const ui = await $.ui.mount({ plugin: 'boss', surface, component: 'ToolUse', props: { tool_use_id: 't1', tool: 'mcp__boss__kpi', input: {}, isRunning: false, isErrored: false, isInterrupted: false } } as never)
    expect((await ui.find({ type: 'Text', text: /Boss Plugin/ }))?.text).toBe('◆ Boss Plugin')
    expect(await ui.find({ type: 'Text', text: /^Cost/ })).toBeTruthy()
    expect(await ui.find({ type: 'Text', text: /more cards:.*help/ })).toBeTruthy()
    expect(await ui.find({ type: 'Text', text: /^0\/20  0 running/ })).toBeTruthy()
    expect((await ui.find({ type: 'Text', text: /researcher/ }))?.text).toBe('researcher ×1')
    await ui.unmount()
  }
})

test('the band draws above the prompt on every surface while a workflow runs', async ($, on) => {
  const files: Record<string, string> = {}
  on('fs.exists', (_, e) => ({ value: String(e.path ?? e).endsWith('policy.json') || String(e.path ?? e) in files }))
  on('fs.read', (_, e) => ({ value: String(e.path ?? e).endsWith('policy.json') ? POLICY : files[String(e.path ?? e)] ?? '' }))
  on('fs.write', (_, e) => { files[String(e.path)] = String(e.text); return { value: undefined } })
  on('fs.list', () => ({ value: [] }))
  on('store.set', () => ({ value: undefined }))
  on('store.get', () => ({ value: undefined }))
  on('session.id', () => ({ value: 's1' }))
  on('tool.register', () => ({ value: undefined }))
  on('command.register', () => ({ value: { command: 'sage-board' } }))
  mock.clock(on)
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/', surface: 'vscode', isInteractive: true })
  await $.tool.call({ tool: 'mcp__boss__workflow_start', goal: 'g', done_when: ['d'], steps: [{ id: 'edit', title: 'Edit it', owner: 'builder:editor' }] } as never)
  for (const surface of ['terminal', 'desktop', 'vscode', 'mobile'] as const) {
    const ui = await $.ui.mount({ plugin: 'boss', surface, component: 'AbovePrompt', props: { hasSurvey: false, isCollapsed: false, isWorking: false, maxRows: 10, bodyColumns: 100 } } as never)
    // ui.mount throws when the surface refuses the tree, so this also guards every prop the band uses.
    expect(await ui.find({ type: 'Button', label: 'Board' })).toBeTruthy()
    await ui.unmount()
  }
})
