import { expect, test } from 'claude-code/testing'
test('debug', async ($, on) => {
  on('tool.call', () => ({ result: 'ran' }))
  const r = await $.tool.call({ tool: 'Bash', command: 'rm -rf /tmp/x' } as any).catch((err) => ({ err: String(err) }))
  console.log('Bash =>', JSON.stringify(r).slice(0, 200))
  expect(1).toBe(1)
})
