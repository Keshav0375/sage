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
const DONE_WORDS = ['DONE', 'FINDINGS', 'CLEAN', 'CONTEXT', 'EVIDENCE', 'OPTIONS', 'CLAIMS', 'TICKETS', 'PUBLISHED', 'RESULTS', 'VERDICT', 'SCORE', 'PASS', 'GREEN']
const FAIL_WORDS = ['FAILED', 'FAIL', 'RED', 'GAP', 'HALT']

/** The leading keyword of a reply's first line, through markdown and punctuation, and the text after it. */
function keyword(text: string): { first: string; word: string; rest: string } {
  const first = String(text ?? '').trim().split('\n')[0]?.trim() ?? ''
  const m = first.match(/^[#>*_`\s]*([A-Z]+)(?![\w'-])(?:\s|[*_`]|[:.,;!](?=\s|$|[*_`]))*(.*)$/)
  return { first, word: m?.[1] ?? '', rest: (m?.[2] ?? '').replace(/\*\*|__|`/g, '').trim() }
}

/** The pass or fail word of a "VERDICT ..." line, or of the keyword itself. */
function verdictWord(word: string, rest: string): string | undefined {
  return word === 'VERDICT' ? rest.match(/\b(PASS|GREEN|FAIL|FAILED|RED)\b/)?.[1] : word || undefined
}

/** First line of a reply: a done keyword, a fail keyword (or VERDICT RED or FAIL), or a bare claim. */
export function replyVerdict(text: string): { kind: 'done' | 'failed' | 'claim'; detail: string } {
  const { first, word, rest: after } = keyword(text)
  const rest = after.slice(0, 160)
  if (FAIL_WORDS.includes(word)) return { kind: 'failed', detail: `${word === 'FAILED' ? '' : word + ' '}${rest}`.trim() || 'no reason given' }
  if (word === 'VERDICT' && FAIL_WORDS.includes(verdictWord(word, after) ?? '')) return { kind: 'failed', detail: `verdict ${rest}`.slice(0, 160) }
  if (DONE_WORDS.includes(word)) return { kind: 'done', detail: rest || word }
  return { kind: 'claim', detail: first.slice(0, 160) }
}

export type Check = { outcome: 'passed' | 'failed' | 'blocked'; verdict: string; defects?: number }

/**
 * What a checker decided about the work it checked. Blocked: the reply states no pass or fail
 * (FAILED as its first word: it could not finish; GAP, HALT, BLOCKED; CLAIMS with no overall verdict).
 */
export function checkOutcome(text: string): Check {
  const { first, word, rest } = keyword(text)
  const verdict = verdictWord(word, rest)
  const stated = first.match(/\b(\d+)\s+(?:defects?|findings?)\b|\b(?:defects?|findings?)\s*[:=]\s*(\d+)/i)
  const known = [...DONE_WORDS, ...FAIL_WORDS, 'BLOCK', 'BLOCKED'].includes(verdict ?? '')
  const check = (outcome: Check['outcome']): Check => ({ outcome, verdict: known ? verdict! : 'none', defects: stated ? Number(stated[1] ?? stated[2]) : undefined })
  // "FAILED <reason>": the checker could not finish, which says nothing about the work
  if (word === 'FAILED') return check('blocked')
  // BLOCK is the fact gate's fail word
  if (['FAIL', 'FAILED', 'RED', 'BLOCK'].includes(verdict ?? '')) return check('failed')
  if (['PASS', 'GREEN', 'CLEAN'].includes(verdict ?? '')) return check('passed')
  if (verdict === 'FINDINGS') {
    // the builder checkers' own severity rule: a blocker or a fix fails, notes alone do not
    const marked = (re: string) => new RegExp(`^[\\s\\-*\\d.)\`]*(?:${re})`, 'm').test(text)
    return check(marked('🚨|⚠') ? 'failed' : marked('💡|ARCH-GAP') ? 'passed' : 'blocked')
  }
  return check('blocked')
}
