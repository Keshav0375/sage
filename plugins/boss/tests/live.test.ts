import { expect, test } from 'claude-code/testing'
import { pluginOf, pluginUses, activity, spark, activitySvg, cursiveSvg } from '../hooks/live.ts'
import { cardFor, CARD_KINDS } from '../hooks/cards.ts'
import { computeKpis } from '../hooks/kpi.ts'

const ev = (type: string, extra: Record<string, unknown> = {}) => ({ ts: '2026-12-20T10:00:00.000Z', type, session: 's', ...extra }) as never

test('pluginOf reads agent types, skills and plugin MCP tools', () => {
  expect(pluginOf('builder:editor')).toBe('builder')
  expect(pluginOf('mcp__plugin_gimme-job_playwright__browser_click')).toBe('gimme-job')
  expect(pluginOf('mcp__plugin_researcher_aws-knowledge__aws___read_documentation')).toBe('researcher')
  expect(pluginOf('mcp__claude_ai_Gmail__send_message')).toBeUndefined()
  expect(pluginOf('Read')).toBeUndefined()
})

test('pluginUses counts other plugins, most used first, and leaves boss out', () => {
  const uses = pluginUses([
    ev('worker.started', { agent_type: 'boss:executor' }),
    ev('worker.started', { agent_type: 'builder:editor' }),
    ev('tool.called', { data: { tool: 'mcp__plugin_researcher_exa__web_search_exa' } }),
    ev('tool.called', { data: { tool: 'Skill', skill: 'researcher:research' } }),
    ev('tool.called', { data: { tool: 'mcp__plugin_boss_context7__query-docs' } }),
  ])
  expect(uses).toEqual([{ name: 'researcher', calls: 2 }, { name: 'builder', calls: 1 }])
})

test('activity buckets events by minute and spark scales them', () => {
  const now = Date.parse('2026-12-20T10:00:30.000Z')
  const xs = activity([ev('tool.called'), ev('tool.called'), ev('tool.called', { ts: '2026-12-20T08:00:00.000Z' })], now, 3)
  expect(xs).toEqual([0, 0, 2])
  expect(spark([0, 1, 2])).toBe('▁▅█')
  expect(activitySvg([0, 1, 2])).toContain('<polyline')
})

test('a help card lists every card kind', () => {
  const help = cardFor('help', computeKpis([]))
  for (const k of CARD_KINDS) expect(help.rows.some((r) => r.label === k)).toBe(true)
})

test('cursiveSvg escapes the text and sets a cursive italic face', () => {
  const c = cursiveSvg('a<b & c')
  expect(c.source).toContain('a&lt;b &amp; c')
  expect(c.source).toContain('font-family="cursive"')
  expect(c.width).toBeGreaterThan(0)
})
