// The workflow state machine. State lives in memory/workflows/<id>/workflow.json, outside any work
// branch, so a failed branch or a dead session loses no progress. Pure functions only.

export type StepStatus = 'pending' | 'running' | 'done' | 'failed' | 'skipped'
export type WorkflowStatus = 'active' | 'waiting_user' | 'done' | 'failed' | 'cancelled'
export type AgentStatus = 'running' | 'completed' | 'failed' | 'stopped' | 'time_out'

export type Step = {
  id: string
  title?: string
  owner?: string
  status: StepStatus
  artifacts: string[]
  verified_by?: string
  reason?: string
  updated?: string
}

export type AgentRec = {
  id: string
  type: string
  role: string
  parent?: string
  depth: number
  model?: string
  effort?: string
  step?: string
  attempt: number
  started: number
  deadline?: number
  ended?: number
  status: AgentStatus
  usd: number
  tokens: number
  verdict?: string
}

export type Approval = { question: string; at: string; answer?: string; answered?: string }

export type Workflow = {
  id: string
  project?: string
  goal: string
  done_when: string[]
  status: WorkflowStatus
  policy_version: number
  session: string
  created: string
  updated: string
  steps: Step[]
  agents: Record<string, AgentRec>
  usd: number
  /** Totals when the current chat took over; the caps count from here. Absent: the chat that started it. */
  window?: { session: string; usd: number; agents: number }
  next?: string
  reason?: string
  approvals: Approval[]
}

const STEP_STATUSES: StepStatus[] = ['pending', 'running', 'done', 'failed', 'skipped']
const slug = (s: string) => String(s).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40)

export function newWorkflowId(now: Date, rand: number): string {
  const p = (n: number) => String(n).padStart(2, '0')
  const tag = Math.floor(rand * 0xffff).toString(16).padStart(4, '0')
  return `wf-${now.getFullYear()}${p(now.getMonth() + 1)}${p(now.getDate())}-${p(now.getHours())}${p(now.getMinutes())}-${tag}`
}

export type StartInput = { goal: string; project?: string; done_when?: string[]; steps?: { id?: string; title?: string; owner?: string }[] }

export function startWorkflow(input: StartInput, id: string, session: string, policyVersion: number, now: Date): Workflow | { error: string } {
  const goal = String(input.goal ?? '').trim()
  if (!goal) return { error: 'A workflow needs a goal.' }
  const done = (input.done_when ?? []).map(String).filter(Boolean)
  if (!done.length) return { error: 'A workflow needs done_when: 1-6 checks that say when it is finished (the scope gate).' }
  const steps: Step[] = []
  for (const s of input.steps ?? []) {
    const sid = slug(s.id || s.title || '')
    if (!sid || steps.some((x) => x.id === sid)) continue
    steps.push({ id: sid, title: s.title, owner: s.owner, status: 'pending', artifacts: [] })
  }
  if (!steps.length) return { error: 'A workflow needs at least one step (id, title, owner scope).' }
  const ts = now.toISOString()
  return {
    id, project: input.project, goal, done_when: done, status: 'active', policy_version: policyVersion, session,
    created: ts, updated: ts, steps, agents: {}, usd: 0, approvals: [], next: `step ${steps[0].id}: brief ${steps[0].owner ?? 'its scope'}`,
  }
}

export type StepUpdate = { step: string; status: StepStatus; artifacts?: string[]; verified_by?: string; reason?: string; next?: string }

/**
 * Changes one step. `done` needs a verifier that is not the maker: the user, or an agent of this
 * workflow whose type is a checker, that completed, and that did not make an artifact of the step.
 */
export function updateStep(wf: Workflow, u: StepUpdate, checkers: string[], now: Date, makers: string[] = []): Workflow | { error: string } {
  if (wf.status === 'cancelled' || wf.status === 'done') return { error: `Workflow ${wf.id} is ${wf.status}.` }
  const i = wf.steps.findIndex((s) => s.id === u.step)
  if (i < 0) return { error: `No step ${u.step}. Steps: ${wf.steps.map((s) => s.id).join(', ')}. Add one with add_step.` }
  if (!STEP_STATUSES.includes(u.status)) return { error: `Unknown status ${u.status}.` }
  const step = wf.steps[i]
  const artifacts = [...new Set([...(step.artifacts ?? []), ...(u.artifacts ?? []).map(String)])]
  if (u.status === 'done') {
    const v = String(u.verified_by ?? '').trim()
    if (!v) return { error: `Step ${u.step} cannot be done without verified_by: the id of a checker agent that verified it with evidence, or "user". No agent declares its own success.` }
    if (v !== 'user') {
      const rec = wf.agents[v]
      if (!rec) return { error: `verified_by ${v} is not an agent of workflow ${wf.id}. Use the agent id from its worker.completed event.` }
      if (!checkers.includes(rec.type)) return { error: `${rec.type} is not a checker. Checkers: ${checkers.join(', ')}.` }
      if (rec.status !== 'completed') return { error: `Checker ${v} has status ${rec.status}; it must complete first.` }
      if (rec.verdict === 'failed') return { error: `Checker ${v} reported FAILED or RED; the step is not done.` }
      if (rec.step && rec.step !== u.step) return { error: `Checker ${v} worked on step ${rec.step}, not ${u.step}.` }
      if (makers.includes(v)) return { error: `Agent ${v} wrote an artifact of step ${u.step}; a maker cannot verify its own work.` }
    }
    if (!artifacts.length) return { error: `Step ${u.step} has no artifacts. Name the files it produced.` }
  }
  if (u.status === 'failed' && !String(u.reason ?? '').trim()) return { error: 'A failed step needs a reason; it goes to failure memory.' }
  const steps = [...wf.steps]
  steps[i] = { ...step, status: u.status, artifacts, verified_by: u.verified_by ?? step.verified_by, reason: u.reason ?? step.reason, updated: now.toISOString() }
  const pending = steps.find((s) => s.status === 'pending' || s.status === 'running')
  const next = u.next ?? (pending ? `step ${pending.id}: brief ${pending.owner ?? 'its scope'}` : 'complete the workflow')
  return { ...wf, steps, next, updated: now.toISOString() }
}

export function addStep(wf: Workflow, s: { id?: string; title?: string; owner?: string }, now: Date): Workflow | { error: string } {
  const sid = slug(s.id || s.title || '')
  if (!sid) return { error: 'A step needs an id or title.' }
  if (wf.steps.some((x) => x.id === sid)) return { error: `Step ${sid} exists.` }
  return { ...wf, steps: [...wf.steps, { id: sid, title: s.title, owner: s.owner, status: 'pending', artifacts: [] }], updated: now.toISOString() }
}

export function completeWorkflow(wf: Workflow, now: Date): Workflow | { error: string } {
  const open = wf.steps.filter((s) => s.status !== 'done' && s.status !== 'skipped')
  if (open.length) return { error: `Not complete: ${open.map((s) => `${s.id} (${s.status})`).join(', ')}. Every step must be verified done or skipped.` }
  return { ...wf, status: 'done', next: undefined, updated: now.toISOString() }
}

export function failWorkflow(wf: Workflow, reason: string, now: Date): Workflow {
  return { ...wf, status: 'failed', reason, next: undefined, updated: now.toISOString() }
}

export function cancelWorkflow(wf: Workflow, reason: string, now: Date): Workflow {
  return { ...wf, status: 'cancelled', reason, next: undefined, updated: now.toISOString() }
}

export function requestApproval(wf: Workflow, question: string, now: Date): Workflow {
  return { ...wf, status: 'waiting_user', approvals: [...wf.approvals, { question, at: now.toISOString() }], updated: now.toISOString() }
}

export function resolveApproval(wf: Workflow, answer: string, now: Date): Workflow {
  const approvals = [...wf.approvals]
  const i = approvals.map((a) => !a.answer).lastIndexOf(true)
  if (i >= 0) approvals[i] = { ...approvals[i], answer, answered: now.toISOString() }
  return { ...wf, status: 'active', approvals, updated: now.toISOString() }
}

/** How many agents of this type already ran for the step; the next spawn is that number plus one. */
export function priorAttempts(wf: Workflow | undefined, step: string | undefined, type: string, parent?: string): number {
  if (!wf || !step) return 0
  // only failed tries count: a second worker of the same type on a new task is not a retry
  // and only under the same parent: parallel coordinators share a step and a type
  return Object.values(wf.agents).filter((a) => a.step === step && a.type === type && a.parent === parent && (a.status === 'failed' || a.status === 'time_out')).length
}

/** Finished steps (done or skipped) out of all steps, 0 to 100. Time used says nothing about this. */
export const percentDone = (wf: Workflow): number => Math.round((100 * wf.steps.filter((s) => s.status === 'done' || s.status === 'skipped').length) / Math.max(1, wf.steps.length))

export const workerCount = (wf: Workflow): number => Object.keys(wf.agents).length

/** A new chat takes the workflow over with a full budget; the same chat keeps what it has spent. */
export function openWindow(wf: Workflow, session: string): Workflow {
  if ((wf.window?.session ?? wf.session) === session) return wf
  return { ...wf, window: { session, usd: wf.usd, agents: workerCount(wf) } }
}

/** What the current chat has spent on the workflow; the caps compare with this. */
export const spent = (wf: Workflow) => ({ usd: wf.usd - (wf.window?.usd ?? 0), workers: workerCount(wf) - (wf.window?.agents ?? 0) })

/** The text the user pastes in a new chat when a cap is reached. */
export const handoffPrompt = (wf: Workflow): string =>
  `Continue workflow ${wf.id}. Call mcp__boss__status with resume "${wf.id}", then do its NEXT action. Goal: ${wf.goal}`

export function parseWorkflow(text: string | undefined): Workflow | undefined {
  if (!text) return undefined
  try {
    const w = JSON.parse(text)
    if (!w || typeof w.id !== 'string' || !Array.isArray(w.steps)) return undefined
    return { agents: {}, approvals: [], usd: 0, done_when: [], ...w }
  } catch {
    return undefined
  }
}

/** The block the boss reads in every prompt and keeps through compaction. */
export function resumeBlock(wf: Workflow): string {
  const icon: Record<StepStatus, string> = { pending: '·', running: '▶', done: '✓', failed: '✗', skipped: '–' }
  const lines = [
    `Active workflow ${wf.id} (${wf.status})${wf.project ? `, project ${wf.project}` : ''}: ${wf.goal}`,
    `done when: ${wf.done_when.join('; ')}`,
    `steps: ${wf.steps.map((s) => `${icon[s.status]} ${s.id}${s.owner ? ` [${s.owner}]` : ''}`).join('  ')}`,
    `cost so far: $${wf.usd.toFixed(2)}; agents: ${workerCount(wf)}${wf.window ? ` (this chat: $${spent(wf).usd.toFixed(2)}; ${spent(wf).workers} agents)` : ''}`,
  ]
  const waiting = wf.approvals.filter((a) => !a.answer)
  if (waiting.length) lines.push(`waiting for the user: ${waiting.map((a) => a.question).join(' | ')}`)
  if (wf.next) lines.push(`NEXT: ${wf.next}`)
  lines.push('Briefs start with "workflow: <id>  step: <step>". Record each step with mcp__boss__step; done needs verified_by.')
  return lines.join('\n')
}
