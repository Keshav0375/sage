// The event vocabulary. One JSON line per event; KPIs, cards, failures and resume read only these.

export const EVENT_TYPES = [
  'workflow.started', 'workflow.step', 'workflow.completed', 'workflow.failed', 'workflow.cancelled',
  'worker.started', 'worker.completed', 'worker.failed', 'worker.time_out', 'worker.retry',
  'tool.called', 'model.called', 'model.failed', 'artifact.created', 'policy.denied', 'hook.error',
  'approval.requested', 'approval.resolved', 'budget.exceeded',
  'worker.progress', 'loop.detected', 'limit.warning', 'check.started', 'check.passed', 'check.failed', 'check.blocked',
] as const

export type EventType = (typeof EVENT_TYPES)[number]

export type FactoryEvent = {
  v: 1
  ts: string
  type: EventType
  session: string
  workflow?: string
  step?: string
  agent?: string
  agent_type?: string
  role?: string
  parent?: string
  model?: string
  effort?: string
  usd?: number
  data?: Record<string, unknown>
}

export type EventFields = Omit<FactoryEvent, 'v' | 'ts' | 'type' | 'session'>

/** A new event; undefined and empty fields are left out so lines stay short. */
export function makeEvent(type: EventType, session: string, now: Date, fields: EventFields = {}): FactoryEvent {
  const e: FactoryEvent = { v: 1, ts: now.toISOString(), type, session }
  for (const [k, v] of Object.entries(fields)) {
    if (v === undefined || v === '' || (k === 'data' && v && Object.keys(v as object).length === 0)) continue
    ;(e as Record<string, unknown>)[k] = v
  }
  return e
}

export function parseLines(text: string | undefined): FactoryEvent[] {
  const out: FactoryEvent[] = []
  for (const line of String(text ?? '').split('\n')) {
    if (!line.trim()) continue
    try {
      const e = JSON.parse(line)
      if (e && e.v === 1 && EVENT_TYPES.includes(e.type)) out.push(e)
    } catch {
      // a torn line from a crash is skipped
    }
  }
  return out
}

export const toLines = (events: FactoryEvent[]): string => events.map((e) => JSON.stringify(e)).join('\n') + (events.length ? '\n' : '')

/** The local day of a timestamp, as the events folder names it. */
export function dayOf(d: Date): string {
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

// Reply keywords of the agents (boss:ground-rules handoff contract). GAP and HALT mean blocked.
const DONE_WORDS = ['DONE', 'FINDINGS', 'CLEAN', 'CONTEXT', 'EVIDENCE', 'OPTIONS', 'CLAIMS', 'TICKETS', 'PUBLISHED', 'RESULTS', 'VERDICT', 'SCORE']
const FAIL_WORDS = ['FAILED', 'GAP', 'HALT']

/** First line of a reply: a done keyword, a fail keyword (or VERDICT RED), or a bare claim. */
export function replyVerdict(text: string): { kind: 'done' | 'failed' | 'claim'; detail: string } {
  const first = String(text ?? '').trim().split('\n')[0]?.trim() ?? ''
  const m = first.match(/^(?:\*\*)?([A-Z]+)(?:\*\*)?(?:[:\s]+(.*))?$/)
  const word = m?.[1] ?? ''
  const rest = (m?.[2] ?? '').slice(0, 160)
  if (FAIL_WORDS.includes(word)) return { kind: 'failed', detail: `${word === 'FAILED' ? '' : word + ' '}${rest}`.trim() || 'no reason given' }
  if (word === 'VERDICT' && /\bRED\b/.test(rest)) return { kind: 'failed', detail: `verdict ${rest}`.slice(0, 160) }
  if (DONE_WORDS.includes(word)) return { kind: 'done', detail: rest || word }
  return { kind: 'claim', detail: first.slice(0, 160) }
}
