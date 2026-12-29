// KPI cards as plain data. register.tsx draws them in chat (under the kpi tool's row) and in the
// board pane; scripts/board.py draws the same data as HTML from memory/kpi/latest.json.
import type { BossCard, BossRow } from '../types'
import type { Kpis } from './kpi.ts'
import { pct, top, bar } from './kpi.ts'
import { money, compact } from './cost.ts'
import type { Workflow } from './workflow.ts'

export const CARD_KINDS = ['overview', 'workflow', 'cost', 'workers', 'policy', 'failures', 'health', 'help'] as const
export type CardKind = (typeof CARD_KINDS)[number]

const rate = (x: number | undefined, good: number, bad: number, inverse = false): BossRow['tone'] => {
  if (x === undefined) return 'subtle'
  const v = inverse ? 1 - x : x
  return v >= good ? 'success' : v <= bad ? 'error' : 'warning'
}

function bars(c: Record<string, number>, fmt: (n: number) => string): BossRow[] {
  const rows = top(c, 5)
  const max = Math.max(1e-9, ...rows.map(([, v]) => v))
  return rows.map(([label, v]) => ({ label, value: fmt(v), bar: bar(v / max, 10), share: v / max }))
}

export function overviewCard(k: Kpis): BossCard {
  return {
    kind: 'overview',
    title: 'Sage · overview',
    rows: [
      { label: 'workflows', value: `${k.workflows.active} active · ${k.workflows.completed} done · ${k.workflows.failed} failed` },
      { label: 'success', value: pct(k.successRate), tone: rate(k.successRate, 0.8, 0.5) },
      { label: 'verified steps', value: pct(k.verificationRate), tone: rate(k.verificationRate, 0.99, 0.8) },
      { label: 'workers', value: `${k.workers.started} started · ${pct(k.workerFailureRate)} failed`, tone: rate(k.workerFailureRate, 0.9, 0.7, true) },
      { label: 'cost', value: `${money(k.usd.total)} · ${compact(k.tokens.total)} tokens` },
      { label: 'policy denials', value: String(k.denials.total), tone: k.denials.total ? 'warning' : 'subtle' },
      { label: 'waiting on you', value: String(k.approvalsPending), tone: k.approvalsPending ? 'claude' : 'subtle' },
    ],
    foot: k.since ? `${k.since.slice(0, 16).replace('T', ' ')} → ${String(k.until).slice(11, 16)}` : 'no events yet',
  }
}

export function costCard(k: Kpis): BossCard {
  return {
    kind: 'cost',
    title: `Cost · ${money(k.usd.total)}`,
    rows: [...bars(k.usd.byModel, money), { label: '— by role', value: '', tone: 'subtle' }, ...bars(k.usd.byRole, money)],
    foot: `${compact(k.tokens.total)} tokens counted`,
  }
}

export function workersCard(k: Kpis): BossCard {
  const w = k.workers
  return {
    kind: 'workers',
    title: `Workers · ${w.started}`,
    rows: [
      { label: 'completed', value: String(w.completed), tone: 'success' },
      { label: 'failed', value: String(w.failed), tone: w.failed ? 'error' : 'subtle' },
      { label: 'timed out', value: String(w.timedOut), tone: w.timedOut ? 'warning' : 'subtle' },
      { label: 'retries', value: String(w.retries), tone: w.retries ? 'warning' : 'subtle' },
      { label: 'median time', value: k.medianWorkerMs === undefined ? '–' : `${Math.round(k.medianWorkerMs / 1000)}s` },
      ...bars(w.byModel, String),
    ],
  }
}

export function policyCard(k: Kpis): BossCard {
  return {
    kind: 'policy',
    title: `Policy · ${k.denials.total} denied`,
    rows: k.denials.total ? bars(k.denials.byRule, String) : [{ label: 'no denials', value: '✓', tone: 'success' }],
    foot: `${k.artifacts} artifacts with provenance · ${k.toolCalls} tool calls`,
  }
}

export function failuresCard(k: Kpis): BossCard {
  return {
    kind: 'failures',
    title: 'Top failure reasons',
    rows: k.topFailures.length ? k.topFailures.map((f) => ({ label: f.reason, value: `×${f.count}`, tone: 'error' as const })) : [{ label: 'no failures', value: '✓', tone: 'success' }],
    foot: 'memory/failures.jsonl feeds the next plan',
  }
}

const secs = (ms: number | undefined) => (ms === undefined ? '–' : `${(ms / 1000).toFixed(1)}s`)

export function healthCard(k: Kpis): BossCard {
  const c = k.checks
  const b = k.briefs
  const firstTry = [['clean', b.clean], ['warned', b.warned]] as const
  return {
    kind: 'health',
    title: `Health · ${k.models.errors} model errors · ${k.tools.errors} tool errors`,
    rows: [
      { label: 'model time', value: `median ${secs(k.models.medianMs)} · p95 ${secs(k.models.p95Ms)}` },
      { label: 'tool time', value: `median ${secs(k.tools.medianMs)} · p95 ${secs(k.tools.p95Ms)}` },
      { label: 'check pass rate', value: `${pct(k.checkPassRate)} · ${c.passed} passed · ${c.failed} failed · ${c.blocked} blocked`, tone: rate(k.checkPassRate, 0.8, 0.5) },
      { label: 'loops', value: String(k.loops), tone: k.loops ? 'warning' : 'subtle' },
      { label: 'limit warnings', value: String(k.limitWarnings), tone: k.limitWarnings ? 'warning' : 'subtle' },
      ...bars(k.tools.errorsByTool, String),
      ...firstTry.filter(([, t]) => t.total).map(([name, t]) => ({ label: `first try, ${name} brief`, value: `${pct(t.ok / t.total)} · ${t.ok}/${t.total}` })),
      ...top(b.byWarning, 3).map(([name, n]) => ({ label: `brief warning: ${name}`, value: `×${n}`, tone: 'warning' as const })),
    ],
    foot: `${k.models.calls} model calls · ${k.toolCalls} tool calls`,
  }
}

export function workflowCard(wf: Workflow): BossCard {
  const icon = { pending: '·', running: '▶', done: '✓', failed: '✗', skipped: '–' } as const
  const tone = { pending: 'subtle', running: 'claude', done: 'success', failed: 'error', skipped: 'subtle' } as const
  const agents = Object.values(wf.agents)
  const running = agents.filter((a) => a.status === 'running').length
  return {
    kind: 'workflow',
    title: `${wf.id} · ${wf.status}`,
    rows: [
      { label: 'goal', value: wf.goal.slice(0, 70) },
      ...wf.steps.map((s) => ({ label: `${icon[s.status]} ${s.id}`, value: s.status === 'done' ? `verified by ${s.verified_by}` : s.reason ?? s.owner ?? '', tone: tone[s.status] })),
      { label: 'agents', value: `${agents.length} (${running} running)` },
      { label: 'cost', value: money(wf.usd) },
    ],
    foot: wf.next ? `next: ${wf.next}` : undefined,
  }
}

/** What each card shows, for the help card. */
export const CARD_HELP: Record<CardKind, string> = {
  overview: 'workflows, success rate, workers, cost, denials',
  workflow: 'the active workflow: steps, checkers, agents, cost',
  cost: 'spend by model and by role',
  workers: 'agents started, failed, timed out, median time',
  policy: 'policy denials by rule, artifacts with provenance',
  failures: 'top failure reasons from memory',
  health: 'model and tool time and errors, check pass rate, loops, limit warnings, brief warnings',
  help: 'this list',
}

export function helpCard(): BossCard {
  return {
    kind: 'help',
    title: 'Boss · what you can ask for',
    rows: [
      ...CARD_KINDS.map((k) => ({ label: k, value: CARD_HELP[k] })),
      { label: '/sage-board', value: 'every card and the activity feed in a pane', tone: 'claude' as const },
    ],
    foot: 'say "show the <name> card" in chat',
  }
}

export function cardFor(kind: string, k: Kpis, wf?: Workflow): BossCard {
  switch (kind) {
    case 'workflow': return wf ? workflowCard(wf) : { kind, title: 'No active workflow', rows: [] }
    case 'cost': return costCard(k)
    case 'workers': return workersCard(k)
    case 'policy': return policyCard(k)
    case 'failures': return failuresCard(k)
    case 'health': return healthCard(k)
    case 'help': return helpCard()
    default: return overviewCard(k)
  }
}

/** The card as plain text: what the model reads as the kpi tool's result. */
export function cardText(c: BossCard): string {
  return [c.title, ...c.rows.map((r) => `  ${r.label}: ${r.value}`), ...(c.foot ? [`  (${c.foot})`] : [])].join('\n')
}
