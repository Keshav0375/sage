// KPIs, computed from events only. The chat cards, the board pane and memory/kpi/latest.json
// all read this one function, so every surface shows the same numbers.
import type { FactoryEvent } from './events.ts'

export type Count = Record<string, number>
export type Tries = { ok: number; total: number }

export type Kpis = {
  since?: string
  until?: string
  workflows: { started: number; completed: number; failed: number; cancelled: number; active: number }
  successRate?: number
  verificationRate?: number
  stepsDone: number
  workers: { started: number; completed: number; failed: number; timedOut: number; retries: number; byRole: Count; byModel: Count; byType: Count }
  workerFailureRate?: number
  medianWorkerMs?: number
  denials: { total: number; byRule: Count }
  usd: { total: number; byModel: Count; byRole: Count; byWorkflow: Count }
  tokens: { total: number; byModel: Count }
  artifacts: number
  toolCalls: number
  approvalsPending: number
  models: { calls: number; errors: number; medianMs?: number; p95Ms?: number }
  tools: { medianMs?: number; p95Ms?: number; errors: number; errorsByTool: Count }
  loops: number
  limitWarnings: number
  checks: { passed: number; failed: number; blocked: number }
  /** passed / (passed + failed); a blocked check decided nothing. */
  checkPassRate?: number
  /** First attempts that ended, by whether the lint warned on the brief. Lines from before the lint count in neither. */
  briefs: { clean: Tries; warned: Tries; byWarning: Count }
  topFailures: { reason: string; count: number }[]
  recent: { ts: string; type: string; text: string }[]
}

const inc = (c: Count, k: string | undefined, by = 1) => {
  const key = k || 'unknown'
  c[key] = (c[key] ?? 0) + by
}

const median = (xs: number[]): number | undefined => {
  if (!xs.length) return undefined
  const s = [...xs].sort((a, b) => a - b)
  const m = Math.floor(s.length / 2)
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2
}

/** Nearest rank: 95 of 100 took this long or less. */
const p95 = (xs: number[]): number | undefined => (xs.length ? [...xs].sort((a, b) => a - b)[Math.ceil(0.95 * xs.length) - 1] : undefined)

const familyLabel = (model: string | undefined) => {
  const m = String(model ?? '').toLowerCase()
  return ['opus', 'sonnet', 'haiku', 'fable', 'mythos'].find((f) => m.includes(f)) ?? (model || 'unknown')
}

/** One-line description of an event for the activity feed. */
export function describe(e: FactoryEvent): string {
  const who = e.agent_type ? e.agent_type.replace(/^.*:/, '') : 'boss'
  const d = e.data ?? {}
  switch (e.type) {
    case 'workflow.started': return `started: ${String(d.goal ?? '').slice(0, 60)}`
    case 'workflow.step': return `step ${e.step} → ${d.status}${d.verified_by ? ` (verified by ${d.verified_by})` : ''}`
    case 'workflow.completed': return `workflow done`
    case 'workflow.failed': return `workflow failed: ${String(d.reason ?? '').slice(0, 60)}`
    case 'workflow.cancelled': return `workflow cancelled`
    case 'worker.started': return `${who} started on ${familyLabel(e.model)}/${e.effort ?? '-'}`
    case 'worker.completed': return `${who} done in ${Math.round(Number(d.duration_ms ?? 0) / 1000)}s`
    case 'worker.failed': return `${who} failed: ${String(d.reason ?? '').slice(0, 60)}`
    case 'worker.time_out': return `${who} timed out`
    case 'worker.retry': return `${who} retry ${d.attempt}`
    case 'artifact.created': return `${who} wrote ${String(d.path ?? '').split('/').slice(-2).join('/')}`
    case 'policy.denied': return `denied ${d.rule}: ${who}`
    case 'approval.requested': return `asks you: ${String(d.question ?? '').slice(0, 60)}`
    case 'approval.resolved': return `you answered`
    case 'budget.exceeded': return `budget hit: ${d.cap}`
    case 'model.failed': return `${who} model error: ${String(d.error ?? '').slice(0, 60)}`
    case 'loop.detected': return `${who} loops on ${d.tool} ×${d.count}`
    case 'limit.warning': return `${who} near ${d.limit}: ${d.used}/${d.cap}`
    case 'brief.warned': return `${who} brief warned: ${(d.warnings as string[] | undefined)?.join(', ')}`
    case 'check.started': return `${who} checks ${d.checked_step ?? 'work'}`
    case 'check.passed':
    case 'check.failed':
    case 'check.blocked': return `${who} ${e.type.replace('.', ' ')}`
    default: return e.type
  }
}

export function computeKpis(events: FactoryEvent[], recentN = 8): Kpis {
  const k: Kpis = {
    workflows: { started: 0, completed: 0, failed: 0, cancelled: 0, active: 0 },
    stepsDone: 0,
    workers: { started: 0, completed: 0, failed: 0, timedOut: 0, retries: 0, byRole: {}, byModel: {}, byType: {} },
    denials: { total: 0, byRule: {} },
    usd: { total: 0, byModel: {}, byRole: {}, byWorkflow: {} },
    tokens: { total: 0, byModel: {} },
    artifacts: 0,
    toolCalls: 0,
    approvalsPending: 0,
    models: { calls: 0, errors: 0 },
    tools: { errors: 0, errorsByTool: {} },
    loops: 0,
    limitWarnings: 0,
    checks: { passed: 0, failed: 0, blocked: 0 },
    briefs: { clean: { ok: 0, total: 0 }, warned: { ok: 0, total: 0 }, byWarning: {} },
    topFailures: [],
    recent: [],
  }
  const durations: number[] = []
  const modelMs: number[] = []
  const toolMs: number[] = []
  const failures: Count = {}
  let verified = 0
  // linted first attempts that have not ended, by session and agent
  const tries = new Map<string, { warned: boolean; timedOut?: boolean }>()
  const ended = (e: FactoryEvent, ok: boolean) => {
    const key = `${e.session} ${e.agent}`
    const t = tries.get(key)
    if (!t) return
    tries.delete(key)
    const bucket = k.briefs[t.warned ? 'warned' : 'clean']
    bucket.total++
    if (ok && !t.timedOut) bucket.ok++
  }
  const open = new Set<string>()
  for (const e of events) {
    if (!k.since || e.ts < k.since) k.since = e.ts
    if (!k.until || e.ts > k.until) k.until = e.ts
    const d = e.data ?? {}
    if (e.usd) {
      k.usd.total += e.usd
      inc(k.usd.byModel, familyLabel(e.model), e.usd)
      inc(k.usd.byRole, e.role ?? 'boss', e.usd)
      if (e.workflow) inc(k.usd.byWorkflow, e.workflow, e.usd)
    }
    const tokens = Number(d.tokens ?? 0)
    if (tokens) {
      k.tokens.total += tokens
      inc(k.tokens.byModel, familyLabel(e.model), tokens)
    }
    switch (e.type) {
      case 'workflow.started': k.workflows.started++; if (e.workflow) open.add(e.workflow); break
      case 'workflow.completed': k.workflows.completed++; if (e.workflow) open.delete(e.workflow); break
      case 'workflow.failed': k.workflows.failed++; inc(failures, String(d.reason ?? 'unknown')); if (e.workflow) open.delete(e.workflow); break
      case 'workflow.cancelled': k.workflows.cancelled++; if (e.workflow) open.delete(e.workflow); break
      case 'workflow.step':
        if (d.status === 'done') { k.stepsDone++; if (d.verified_by) verified++ }
        break
      case 'worker.started':
        k.workers.started++
        inc(k.workers.byRole, e.role)
        inc(k.workers.byModel, familyLabel(e.model))
        inc(k.workers.byType, e.agent_type)
        if (d.brief_warnings && d.attempt === 1) {
          const names = (d.brief_warnings as { names?: string[] }).names ?? []
          names.forEach((n) => inc(k.briefs.byWarning, n))
          tries.set(`${e.session} ${e.agent}`, { warned: names.length > 0 })
        }
        break
      case 'worker.completed': k.workers.completed++; ended(e, true); if (typeof d.duration_ms === 'number') durations.push(d.duration_ms); break
      case 'worker.failed': k.workers.failed++; ended(e, false); inc(failures, `${e.agent_type ?? 'agent'}: ${String(d.reason ?? 'unknown').slice(0, 80)}`); break
      case 'worker.time_out': {
        k.workers.timedOut++
        inc(failures, `${e.agent_type ?? 'agent'}: timeout`)
        const t = tries.get(`${e.session} ${e.agent}`)
        if (t) t.timedOut = true
        break
      }
      case 'worker.retry': k.workers.retries++; break
      case 'policy.denied': k.denials.total++; inc(k.denials.byRule, String(d.rule ?? 'unknown')); break
      case 'artifact.created': k.artifacts++; break
      case 'tool.called':
        k.toolCalls++
        if (typeof d.duration_ms === 'number') toolMs.push(d.duration_ms)
        if (d.ok === false) { k.tools.errors++; inc(k.tools.errorsByTool, String(d.tool ?? 'unknown')) }
        break
      case 'model.called': k.models.calls++; if (typeof d.duration_ms === 'number') modelMs.push(d.duration_ms); break
      case 'model.failed': k.models.calls++; k.models.errors++; if (typeof d.duration_ms === 'number') modelMs.push(d.duration_ms); break
      case 'loop.detected': k.loops++; break
      case 'limit.warning': k.limitWarnings++; break
      case 'check.passed': k.checks.passed++; break
      case 'check.failed': k.checks.failed++; inc(failures, `${e.agent_type ?? 'agent'}: check failed`); break
      case 'check.blocked': k.checks.blocked++; break
      case 'hook.error': inc(failures, `hook ${String(d.hook ?? '?')}: ${String(d.error ?? 'unknown').slice(0, 60)}`); break
      case 'approval.requested': k.approvalsPending++; break
      case 'approval.resolved': k.approvalsPending = Math.max(0, k.approvalsPending - 1); break
    }
  }
  k.workflows.active = open.size
  const closed = k.workflows.completed + k.workflows.failed
  if (closed) k.successRate = k.workflows.completed / closed
  if (k.stepsDone) k.verificationRate = verified / k.stepsDone
  if (k.workers.started) k.workerFailureRate = (k.workers.failed + k.workers.timedOut) / k.workers.started
  k.medianWorkerMs = median(durations)
  Object.assign(k.models, { medianMs: median(modelMs), p95Ms: p95(modelMs) })
  Object.assign(k.tools, { medianMs: median(toolMs), p95Ms: p95(toolMs) })
  const decided = k.checks.passed + k.checks.failed
  if (decided) k.checkPassRate = k.checks.passed / decided
  k.topFailures = Object.entries(failures).sort((a, b) => b[1] - a[1]).slice(0, 5).map(([reason, count]) => ({ reason, count }))
  k.recent = events.filter((e) => !['tool.called', 'model.called', 'worker.progress'].includes(e.type)).slice(-recentN).reverse().map((e) => ({ ts: e.ts, type: e.type, text: describe(e) }))
  return k
}

export const pct = (x: number | undefined): string => (x === undefined ? '–' : `${Math.round(x * 100)}%`)

/** Rows sorted high to low, for bar lists. */
export const top = (c: Count, n = 5): [string, number][] => Object.entries(c).sort((a, b) => b[1] - a[1]).slice(0, n)

/** A text bar of `width` cells for a share between 0 and 1. */
export function bar(share: number, width = 12): string {
  const n = Math.max(0, Math.min(width, Math.round(share * width)))
  return '█'.repeat(n) + '░'.repeat(width - n)
}
