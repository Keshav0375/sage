// The event vocabulary. One JSON line per event; KPIs, cards, failures and resume read only these.

export const EVENT_TYPES = [
  'workflow.started', 'workflow.step', 'workflow.completed', 'workflow.failed', 'workflow.cancelled',
  'worker.started', 'worker.completed', 'worker.failed', 'worker.time_out', 'worker.retry',
  'tool.called', 'model.called', 'model.failed', 'artifact.created', 'policy.denied', 'hook.error',
  'approval.requested', 'approval.resolved', 'budget.exceeded',
  'worker.progress', 'loop.detected', 'limit.warning', 'check.started', 'check.passed', 'check.failed', 'check.blocked',
  'brief.warned',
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
  const rest = (m?.[2] ?? '').replace(/\*\*|__|`/g, '').trim()
  // "PASS/FAIL" is the choice, not the answer
  const choice = /^(PASS|GREEN)$/.test(m?.[1] ?? '') && /^[/|]/.test(rest)
  return { first, word: choice ? '' : (m?.[1] ?? ''), rest }
}

/** The pass or fail word of a "VERDICT ..." line, or of the keyword itself. */
function verdictWord(word: string, rest: string): string | undefined {
  if (word !== 'VERDICT') return word || undefined
  // a choice or a denied pass states nothing
  return /\b(PASS|GREEN)\b(\s*[/|]|\s+is not\b)/.test(rest) ? undefined : rest.match(/\b(PASS|GREEN|FAIL|FAILED|RED)\b/)?.[1]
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

// a verdict the reply declares on its own line, such as "Verdict: FAIL". A pass word counts only when
// the sentence ends there or goes on to say what passed; "PASS/FAIL" and "pass is not possible" do not.
const DECLARED = /^[\s#>*_`-]*verdict[\s*_`]*:[\s*_`]*((?:fail|red)(?![\w/|-])|(?:pass|green)(?=[\s*_`]*(?:$|[.,;:!([—–]|-\s|(?:with|on|for|at)\b)))/i

/** A CLAIMS body line that starts with FAIL and counts more than none, or names a blocker. */
function failLine(line: string): boolean {
  const after = line.match(/^[\s#>*_`-]*FAIL(?:ED|S)?(?![\w-])(.*)$/)?.[1]
  if (after === undefined) return false
  const count = after.match(/^[\s:=(*_`\]-]*(\d+)/)?.[1]
  return count !== undefined ? Number(count) > 0 : /\bblock(?:er|ing)/i.test(after) && !/\b(?:no|none|zero|0)\s+block/i.test(after)
}

export type Check = { outcome: 'passed' | 'failed' | 'blocked'; verdict: string; defects?: number }

/**
 * What a checker decided about the work it checked. Blocked: the reply states no pass or fail
 * (FAILED as its first word: it could not finish; GAP, HALT, BLOCKED; CLAIMS with no overall verdict).
 */
export function checkOutcome(text: string): Check {
  const { first, word, rest } = keyword(text)
  // CLAIMS carries its overall verdict on the same line: "CLAIMS FAIL"
  let verdict = (word === 'CLAIMS' ? rest.match(/^[(\s—–-]*(PASS|FAIL)(?![\w/|-])/)?.[1] : undefined) ?? verdictWord(word, rest)
  // no pass or fail on the first line, and the checker did not say it could not finish: look just below
  if (!['PASS', 'GREEN', 'CLEAN', 'FAIL', 'FAILED', 'RED'].includes(verdict ?? '') && !['FAILED', 'GAP', 'HALT', 'BLOCK', 'BLOCKED'].includes(word)) {
    const lines = String(text ?? '').trim().split('\n')
    const declared = lines.slice(0, 5).map((l) => l.match(DECLARED)?.[1]).find(Boolean)?.toUpperCase()
    verdict = declared ?? (word === 'CLAIMS' && lines.slice(0, 10).some(failLine) ? 'FAIL' : verdict)
  }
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
