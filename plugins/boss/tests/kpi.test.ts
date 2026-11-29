import { expect, test } from 'claude-code/testing'
import { computeKpis, pct, bar } from '../hooks/kpi.ts'
import { makeEvent, parseLines, toLines, replyVerdict } from '../hooks/events.ts'
import { usdOf, familyOf, usageOfStep, money } from '../hooks/cost.ts'
import { frontmatter, parseMarketplace, renderCatalog } from '../hooks/catalog.ts'
import { parsePolicy } from '../hooks/policy.ts'

const T = new Date('2026-11-29T18:00:00Z')
const ev = (type: Parameters<typeof makeEvent>[0], fields = {}) => makeEvent(type, 's1', T, fields)

test('events drop empty fields and round-trip as JSON lines; torn lines are skipped', () => {
  const e = ev('worker.started', { workflow: 'wf-1', agent: 'a1', step: undefined, data: {} })
  expect(e).toEqual({ v: 1, ts: T.toISOString(), type: 'worker.started', session: 's1', workflow: 'wf-1', agent: 'a1' })
  const text = toLines([e, ev('tool.called')]) + '{"v":1,"type":"worker.sta'
  expect(parseLines(text).length).toBe(2)
  expect(parseLines('{"v":1,"type":"made.up","ts":"x","session":"s"}')).toEqual([])
})

test('reply verdicts: DONE, FAILED, VERDICT RED, or a claim', () => {
  expect(replyVerdict('DONE context/p/library/a.md\nevidence: x')).toEqual({ kind: 'done', detail: 'context/p/library/a.md' })
  expect(replyVerdict('FAILED no source answers Q3')).toEqual({ kind: 'failed', detail: 'no source answers Q3' })
  expect(replyVerdict('VERDICT RED\ncriterion...').kind).toBe('failed')
  expect(replyVerdict('VERDICT GREEN').kind).toBe('done')
  expect(replyVerdict('GAP no source for Q2').kind).toBe('failed')
  expect(replyVerdict('EVIDENCE context/p/library/r1/e.md').kind).toBe('done')
  expect(replyVerdict('I think it went well').kind).toBe('claim')
})

const PRICES = parsePolicy(JSON.stringify({ prices: { opus: { input: 4, output: 20, cache_write: 5, cache_read: 0.2 }, haiku: { input: 0.1, output: 0.5, cache_write: 0.125, cache_read: 0.01 } } })).prices

test('cost: family by model id, priced per million tokens', () => {
  expect(familyOf(PRICES, 'claude-opus-5-5')).toBe('opus')
  expect(familyOf(PRICES, 'gpt')).toBeUndefined()
  expect(Math.abs(usdOf(PRICES, "claude-opus-5-5", { input: 1_000_000, output: 100_000, cacheRead: 1_000_000 }) - 6.2) < 1e-9).toBe(true)
  expect(usdOf(PRICES, 'unknown', { input: 1e6 })).toBe(0)
  expect(usageOfStep({ usage: { input_tokens: 5, output_tokens: 2, cache_read_input_tokens: 7 } })).toEqual({ input: 5, output: 2, cacheRead: 7, cacheWrite: 0 })
  expect(money(0.0123)).toBe('$0.012')
  expect(money(12.5)).toBe('$12.50')
})

test('KPIs come from events only', () => {
  const events = [
    ev('workflow.started', { workflow: 'w1', data: { goal: 'g' } }),
    ev('worker.started', { workflow: 'w1', agent: 'a1', agent_type: 'researcher:web-scout', role: 'worker', model: 'claude-haiku-5-5' }),
    ev('worker.completed', { workflow: 'w1', agent: 'a1', role: 'worker', model: 'claude-haiku-5-5', usd: 0.02, data: { duration_ms: 4000, tokens: 1000 } }),
    ev('worker.started', { workflow: 'w1', agent: 'a2', agent_type: 'researcher:skeptic', role: 'checker', model: 'claude-sonnet-5-5' }),
    ev('worker.failed', { workflow: 'w1', agent: 'a2', agent_type: 'researcher:skeptic', data: { reason: 'no sources' } }),
    ev('worker.retry', { workflow: 'w1', data: { attempt: 2 } }),
    ev('policy.denied', { data: { rule: 'concurrency' } }),
    ev('artifact.created', { data: { path: 'context/p/library/a.md' } }),
    ev('workflow.step', { workflow: 'w1', step: 'research', data: { status: 'done', verified_by: 'a3' } }),
    ev('approval.requested', { data: { question: 'q' } }),
    ev('workflow.completed', { workflow: 'w1' }),
    ev('workflow.started', { workflow: 'w2' }),
  ]
  const k = computeKpis(events)
  expect(k.workflows).toEqual({ started: 2, completed: 1, failed: 0, cancelled: 0, active: 1 })
  expect(k.successRate).toBe(1)
  expect(k.verificationRate).toBe(1)
  expect(k.workers).toMatchObject({ started: 2, completed: 1, failed: 1, retries: 1, byModel: { haiku: 1, sonnet: 1 }, byRole: { worker: 1, checker: 1 } })
  expect(k.workerFailureRate).toBe(0.5)
  expect(k.medianWorkerMs).toBe(4000)
  expect(k.denials.byRule).toEqual({ concurrency: 1 })
  expect(Math.abs(k.usd.total - 0.02) < 1e-9).toBe(true)
  expect(k.tokens.byModel).toEqual({ haiku: 1000 })
  expect(k.artifacts).toBe(1)
  expect(k.approvalsPending).toBe(1)
  expect(k.topFailures[0].reason).toContain('no sources')
  expect(k.recent[0].text).toContain('started')
  expect(pct(0.456)).toBe('46%')
  expect(bar(0.5, 4)).toBe('██░░')
})

test('catalog reads frontmatter and the marketplace, and shows policy tiers', () => {
  expect(frontmatter('---\nname: scout\ndescription: "Finds pages"\nmodel: haiku\n---\nbody')).toEqual({ name: 'scout', description: 'Finds pages', model: 'haiku' })
  expect(parseMarketplace('{"plugins":[{"name":"boss","source":"./plugins/boss"},{"name":3}]}')).toEqual([{ name: 'boss', source: './plugins/boss', description: '' }])
  const policy = parsePolicy(JSON.stringify({ agents: { 'researcher:web-scout': { role: 'worker', model: 'haiku' } }, capabilities: { jobs: { lead: 'gimme-job:scout-lead', when: 'job hunt' } } }))
  const text = renderCatalog([{ name: 'researcher', description: 'research', enabled: true, agents: [{ name: 'web-scout', description: 'scouts' }], skills: [{ name: 'run', description: '' }] }], policy)
  expect(text).toContain('researcher:web-scout [worker, haiku/low]')
  expect(text).toContain('/researcher:run')
  expect(text).toContain('jobs: lead gimme-job:scout-lead')
})
