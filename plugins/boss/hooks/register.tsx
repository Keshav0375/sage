// The boss mod: the policy layer of sage. It enforces context/policy.json on every spawn, model
// request and tool call, runs the workflow lifecycle, writes events and provenance to memory/, and
// draws KPI cards in chat, a board pane and a band above the prompt.
// Rules: plugins/factory/skills/software-factory/SKILL.md.
import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'
import type { BossBand, BossBoard, BossCard, BossLive, BossRow } from '../types'

import { mergePolicy, resolveAgent, bossAsParent, decideSpawn, blockedReason, limitsOf, decideTool, parseBrief, briefGaps, relPath, outsideWrite, WRITE_TOOLS } from './policy.ts'
import type { Manifest, PluginSource, Policy, Resolved } from './policy.ts'
import { makeEvent, parseLines, toLines, dayOf, replyVerdict, checkOutcome } from './events.ts'
import type { EventType, EventFields, FactoryEvent } from './events.ts'
import { usdOf, usageOfStep, totalTokens, money } from './cost.ts'
import {
  startWorkflow, updateStep, addStep, completeWorkflow, failWorkflow, cancelWorkflow, requestApproval, resolveApproval,
  priorAttempts, workerCount, percentDone, openWindow, spent, handoffPrompt, parseWorkflow, resumeBlock, newWorkflowId,
} from './workflow.ts'
import type { Workflow, AgentRec, StepStatus } from './workflow.ts'
import { computeKpis } from './kpi.ts'
import { cardFor, cardText, overviewCard, costCard, workersCard, policyCard, failuresCard, workflowCard, healthCard, CARD_KINDS } from './cards.ts'
import { textSvg, type SvgText, pluginOf, pluginUses, activity, spark, activitySvg } from './live.ts'
import { frontmatter, parseMarketplace, renderCatalog } from './catalog.ts'
import type { PluginListing } from './catalog.ts'
import { renderBoard } from './registry.ts'
import { checkBash } from './guard.ts'
import { budgetGuard } from './budget.ts'
import { ticketPaths } from './ledger.ts'
import { setTicketFields } from './tickets.ts'
import { briefLint, inputPaths, BUILT_IN } from './briefs.ts'
import type { Lint } from './briefs.ts'
import { redactCut, shortHash, errorText, toolError, inputHash, loopStep, bashTargets, nearLimits, absPath } from './observe.ts'
import type { LoopState, Limit } from './observe.ts'
import { parseRun, updateRun, runBlock, shouldCompact } from './runs.ts'
import { loadRegistry, projectCard, ticketPath, contextFor, runsText, ledgerSpawn, shipGate, loadRuns } from './project.ts'

const PANE = 'boss-board'
const KPI_TOOL = 'mcp__boss__kpi'

const bandAtom = atom({ plugin: 'boss', key: 'band' } as const, null as BossBand | null, { shape: 'band-3' })
const cardsAtom = atom({ plugin: 'boss', key: 'cards' } as const, {} as Record<string, BossCard>, { shape: 'cards-1' })
const boardAtom = atom({ plugin: 'boss', key: 'board' } as const, null as BossBoard | null, { shape: 'board-1' })
const liveAtom = atom({ plugin: 'boss', key: 'live' } as const, null as BossLive | null, { shape: 'live-1' })

type Live = AgentRec & { workflow?: string; resolved: Resolved; timedOut?: boolean; overBudget?: boolean; toolCount?: number; lastActive?: number }

const BOSS_SECTION = `# You are the boss of sage

The user talks only to you. You decide and route; scopes, coordinators and workers do the work.
- Before planning, call mcp__boss__catalog (what is installed) and read the failure memory in your context.
- A request with more than one step becomes a workflow: mcp__boss__workflow_start with goal, done_when
  (1-6 checks: the scope gate) and steps, each owned by a scope: boss:researcher,
  boss:planner (design, UI style, epics and tickets), boss:executor, boss:reviewer, or a plugin lead from the catalog (gimme-job:scout-lead...).
- The levels: you → scopes (Opus) → boss:coordinator (Sonnet) → workers and checkers (Haiku or Sonnet) → leaves.
  Split a large step into parts that do not overlap and start one scope for each part.
- Write the brief for each task from references/briefs.md of factory:software-factory (first line
  "workflow: <id>  step: <step>  attempt: <n>"). You decide model:, effort:, goal: and done-when: for each
  brief; the mod refuses a brief without them. Never pass chat as context: pass paths.
- Scopes return finished work; only you declare success. Verify each scope result against the user's ask. Record it with mcp__boss__step; done needs
  verified_by = the id of a checker agent that verified it, or "user". No agent declares its own success.
- Ask the user only about scope, money or compliance (mcp__boss__approval). Evidence answers the rest.
- Show progress with mcp__boss__kpi (card: workflow, overview, cost, workers, policy, failures, health, help).
- Small one-step asks (a question, a quick read) you answer directly; spawn Explore for a search.
Load the boss:run skill for the full loop.`

// Session state. Module variables start over on a reload; the files in memory/ do not.
const S = {
  enforceMain: true,
  bossMode: true,
  boardDays: 7,
  progressMs: 60_000,
  rootOption: '',
  root: '',
  session: '',
  policy: undefined as Policy | undefined,
  policyText: '',
  policyError: '',
  policyReadAt: 0,
  loading: undefined as Promise<unknown> | undefined,
  market: [] as ReturnType<typeof parseMarketplace>,
  lastGood: new Map<string, string>(), // the last accepted manifest text of each plugin
  manifests: {} as Record<string, Manifest>,
  pluginProblems: {} as Record<string, string>,
  active: undefined as string | undefined,
  todayLines: [] as FactoryEvent[],
  today: '',
  dirty: false,
  bossUsd: 0, // main-loop cost not yet attached to an event
  agents: new Map<string, Live>(),
  workflows: new Map<string, Workflow>(),
  dirtyWf: new Set<string>(),
  ledgers: new Map<string, string[]>(),
  guardContext: 50,
  guardWindow: 90,
  budget: { context: undefined as number | undefined, window: 0, limits: [] as { kind: string; percent: number }[] },
  liveKey: '',
  lastCompact: 0, // last automatic compaction, so the guard compacts at most once per cooldown
  ticketWrites: Promise.resolve() as Promise<unknown>,
  seq: 0, // makes model call ids unique within a load
  spawnedAt: new Map<string, number>(), // until the agent's first model request
  calls: new Map<string, string>(), // tool_use_id -> the model call that asked for it
  loops: new Map<string, LoopState>(),
  warned: new Set<string>(),
  notes: new Map<string, string[]>(), // limit warnings an agent reads with its next tool result
  progress: undefined as { cancel: () => void } | undefined,
}

function ctxDir() {
  return `${S.root}/context`
}
function memDir() {
  return `${S.root}/memory`
}
function wfDir(id: string) {
  return `${memDir()}/workflows/${id}`
}
function result(text: string) {
  return { result: text }
}
function parseLedger(text: string | undefined): string[] {
  return String(text ?? '').split('\n').filter((l) => l.trim())
}

async function readOr($, path: string): Promise<string | undefined> {
  return (await $.fs.exists(path)) ? String(await $.fs.read(path)) : undefined
}

/** The marketplace plugins with their manifest text. Enabled as settings.json says; all when it says nothing. */
async function pluginSources($): Promise<PluginSource[]> {
  const read = (path: string) => readOr($, path).catch(() => undefined)
  const market = parseMarketplace((await read(`${S.root}/.claude-plugin/marketplace.json`)) ?? '{}')
  if (market.length) S.market = market
  let enabled: Record<string, boolean> = {}
  try {
    enabled = JSON.parse((await read(`${S.root}/.claude/settings.json`)) ?? '{}').enabledPlugins ?? {}
  } catch {
    // unreadable settings: every plugin counts as enabled
  }
  let list = S.market.map((m) => ({ name: m.name, dir: `${S.root}/${m.source.replace(/^\.\//, '')}`, broken: undefined as string | undefined }))
  if (!list.length) {
    // no readable marketplace and none seen before: the manifests cannot be trusted
    for (const top of ['plugins', 'factory']) {
      if (!(await $.fs.exists(`${S.root}/${top}`))) continue
      list.push(...(await $.fs.list(`${S.root}/${top}`)).filter((d) => d.kind === 'dir').map((d) => ({ name: d.name, dir: `${S.root}/${top}/${d.name}`, broken: 'is not read: .claude-plugin/marketplace.json does not parse' })))
    }
  }
  const out: PluginSource[] = []
  for (const p of list) {
    const on = Object.keys(enabled).length === 0 || Object.entries(enabled).some(([k, v]) => v && k.split('@')[0] === p.name)
    const source: PluginSource = { name: p.name, enabled: on }
    try {
      if (await $.fs.exists(`${p.dir}/factory.json`)) {
        if (p.broken) source.broken = p.broken
        else source.text = String(await $.fs.read(`${p.dir}/factory.json`))
      }
    } catch (err) {
      source.broken = `cannot be read: ${err instanceof Error ? err.message : String(err)}`
    }
    out.push(source)
  }
  return out
}

async function readPolicy($) {
  const text = await readOr($, `${ctxDir()}/policy.json`)
  if (text === undefined) {
    S.policy = undefined
    S.policyError = `no policy at ${ctxDir()}/policy.json`
    return
  }
  const plugins = await pluginSources($)
  const key = JSON.stringify([text, plugins])
  if (key === S.policyText && S.policy) return
  try {
    const merged = mergePolicy(text, plugins, S.lastGood)
    S.policy = merged.policy
    S.manifests = merged.used
    S.pluginProblems = merged.problems
    S.policyText = key
    S.policyError = ''
  } catch (err) {
    S.policyError = `context/policy.json does not parse: ${err instanceof Error ? err.message : String(err)}`
  }
}

async function loadPolicy($, force = false): Promise<Policy | undefined> {
  const now = Date.now()
  if (force || now - S.policyReadAt >= 30_000) {
    S.policyReadAt = now
    // a failed read keeps the last good policy; with none, the next call reads again
    S.loading = readPolicy($).catch((err) => {
      if (S.policy) return
      S.policyReadAt = 0
      S.policyError = `the policy cannot be read: ${err instanceof Error ? err.message : String(err)}`
    })
  }
  // callers that arrive during a read wait for it, so none runs without the policy
  await S.loading
  return S.policy
}

/** Bad manifests, for the toast and the context block; '' when all are good. */
const pluginWarning = () => Object.values(S.pluginProblems).join('; ')

// ---- events -------------------------------------------------------------------------------------

// Observability never breaks enforcement: a failed memory write is retried at the next flush and
// never fails the hook that emitted the event.
async function flush($) {
  try {
    if (S.dirty && S.today && S.session) {
      S.dirty = false
      await $.fs.write(`${memDir()}/events/${S.today}/${S.session}.jsonl`, toLines(S.todayLines))
    }
    for (const id of [...S.dirtyWf]) {
      const wf = S.workflows.get(id)
      if (wf) await $.fs.write(`${wfDir(id)}/workflow.json`, JSON.stringify(wf, null, 2) + '\n')
      S.dirtyWf.delete(id)
    }
  } catch {
    S.dirty = true
  }
}

async function emit($, type: EventType, fields: EventFields = {}): Promise<FactoryEvent> {
  const now = new Date()
  const d = dayOf(now)
  if (d !== S.today) {
    await flush($)
    S.today = d
    S.todayLines = parseLines(await readOr($, `${memDir()}/events/${d}/${S.session}.jsonl`).catch(() => undefined))
  }
  const e = makeEvent(type, S.session, now, fields)
  S.todayLines.push(e)
  S.dirty = true
  // per-call events wait for the 5 s clock flush or the next event; the rest are written at once
  if (type !== 'tool.called' && type !== 'model.called' && type !== 'worker.progress') await flush($)
  return e
}

// A hook that throws lets the event through (fail open), and the trace says so: nothing goes untraced.
async function traceHookError($, hook: string, e, error: unknown) {
  const err = error as { message?: string } | undefined
  await emit($, 'hook.error', { agent: e.agentId ?? e.parentAgentId, agent_type: e.subagentType, data: { hook, target: e.tool, error: errorText(err?.message ?? error) } }).catch(() => {})
}

async function remember($, row: Record<string, unknown>) {
  const path = `${memDir()}/failures.jsonl`
  try {
    const prev = (await readOr($, path)) ?? ''
    await $.fs.write(path, prev + JSON.stringify({ ts: new Date().toISOString(), ...row }) + '\n')
  } catch {
    // failure memory is best effort; the event stream still has the failure
  }
}

/** Agents whose reply is a verdict on other work: the checker role, and the review scope. */
const isChecker = (type: string, role: string | undefined) => role === 'checker' || type === 'boss:reviewer'

/** Which text an agent ran on: a hash of its definition file; built-in agents have none. */
async function promptVersion($, type: string): Promise<string | undefined> {
  const [a, b] = type.split(':')
  const source = S.market.find((m) => m.name === a)?.source.replace(/^\.\//, '') ?? `plugins/${a}`
  const path = b ? `${S.root}/${source}/agents/${b}.md` : `${S.root}/.claude/agents/${a}.md`
  const text = await readOr($, path).catch(() => undefined)
  return text ? shortHash(text) : undefined
}

/** The brief lint, with the input paths looked up on disk. */
async function lintBrief($, type: string, prompt: string, attempt: number): Promise<Lint> {
  const missing: string[] = []
  for (const path of inputPaths(prompt)) {
    if (!(await $.fs.exists(path.startsWith('/') ? path : `${S.root}/${path}`).catch(() => true))) missing.push(path)
  }
  return briefLint(prompt, { type, attempt, missing })
}

// ---- workflows ----------------------------------------------------------------------------------

async function getWf($, id: string | undefined): Promise<Workflow | undefined> {
  if (!id) return undefined
  if (S.workflows.has(id)) return S.workflows.get(id)
  const wf = parseWorkflow(await readOr($, `${wfDir(id)}/workflow.json`))
  if (wf) S.workflows.set(id, wf)
  return wf
}

/** Publishes context/ and memory/ (scripts/sync_state.py); a toast only when a person must look. */
async function syncState($, everyMin: number) {
  const r = await $.process.run(['python3', '-I', `${S.root}/plugins/boss/scripts/sync_state.py`, '--root', S.root, '--every-min', String(everyMin)]).catch((err) => ({ stdout: `sync: FAILED ${err}` }))
  const line = String(r?.stdout ?? '').trim()
  if (line.startsWith('sync: FAILED')) $.ui.toast(`boss ${line.slice(0, 200)}`)
}

// A plugin reload clears S.agents; rebuild a running agent from its workflow record on disk.
async function rehydrate($, p, id: string, wfId: string | undefined): Promise<Live | undefined> {
  const rec = (await getWf($, wfId))?.agents?.[id]
  if (!rec) return undefined
  const live: Live = { ...rec, workflow: wfId, resolved: resolveAgent(p, rec.type) }
  S.agents.set(id, live)
  return live
}

function putWf(wf: Workflow) {
  S.workflows.set(wf.id, wf)
  S.dirtyWf.add(wf.id)
}

async function listWorkflows($): Promise<Workflow[]> {
  const dir = `${memDir()}/workflows`
  if (!(await $.fs.exists(dir))) return []
  const out: Workflow[] = []
  for (const d of await $.fs.list(dir)) {
    if (d.kind !== 'dir') continue
    const wf = await getWf($, d.name)
    if (wf) out.push(wf)
  }
  return out.sort((a, b) => b.updated.localeCompare(a.updated))
}

async function refreshBand($) {
  const wf = await getWf($, S.active)
  if (!wf || !S.policy) return update($, bandAtom, () => null)
  const list = Object.values(wf.agents)
  const step = wf.steps.find((s) => s.status === 'running') ?? wf.steps.find((s) => s.status === 'pending')
  const running = list.filter((a) => a.status === 'running')
  // The plugin doing the work now: the newest running non-boss agent's, else the step owner's; boss itself is not shown.
  const worker = running.sort((a, b) => b.started - a.started).map((a) => pluginOf(a.type)).find((p) => p && p !== 'boss')
  const owner = pluginOf(step?.owner)
  const plugin = worker ?? (owner !== 'boss' ? owner : undefined)
  const band: BossBand = { goal: wf.goal, step: step?.title ?? step?.id, plugin, status: wf.status, agents: spent(wf).workers, maxAgents: S.policy.budgets.max_workers_per_workflow }
  return update($, bandAtom, () => band)
}

async function setActive($, id: string | undefined) {
  S.active = id
  await $.store.set(`active:${S.session}`, id ?? null)
  await refreshBand($)
}

/** A boss event; it carries the main-loop cost since the last one (already counted in wf.usd). */
async function bossEvent($, type: EventType, wf: Workflow, data: Record<string, unknown> = {}, step?: string) {
  const usd = S.bossUsd || undefined
  S.bossUsd = 0
  await emit($, type, { workflow: wf.id, step, role: 'boss', model: S.policy?.main.model, usd, data })
}

async function makersOf($, wfId: string, artifacts: string[]): Promise<string[]> {
  const rows = S.ledgers.get(wfId) ?? parseLedger(await readOr($, `${wfDir(wfId)}/artifacts.jsonl`))
  const want = new Set(artifacts.map((a) => relPath(a, S.root)))
  const out = new Set<string>()
  for (const l of rows) {
    try {
      const r = JSON.parse(l)
      // Bash rows are trace only: counting them would refuse verifiers that were allowed before
      if (want.has(r.path) && r.tool !== 'Bash') out.add(r.agent)
    } catch {
      // skip a torn row
    }
  }
  return [...out]
}

async function sweepTimeouts($) {
  const now = Date.now()
  for (const live of S.agents.values()) {
    if (live.status !== 'running' || live.timedOut || !live.deadline || now <= live.deadline) continue
    live.timedOut = true
    await emit($, 'worker.time_out', { workflow: live.workflow, step: live.step, agent: live.id, agent_type: live.type, role: live.role, data: { deadline: new Date(live.deadline).toISOString() } })
  }
}

// ---- progress, limits, loops, files written -----------------------------------------------------

/** One limit.warning per limit at 80% of its cap. The agent reads it with its next tool result. */
async function checkLimits($, live: Live | undefined, wf: Workflow | undefined, agent: string) {
  const b = S.policy?.budgets
  if (!b) return
  const limits: Limit[] = []
  if (live?.deadline) limits.push({ limit: 'agent_time_min', subject: live.id, used: Math.round((Date.now() - live.started) / 6000) / 10, cap: (live.deadline - live.started) / 60_000 })
  if (live && S.policy) {
    const own = limitsOf(S.policy, live.type)
    limits.push({ limit: 'agent_usd', subject: live.id, used: live.usd, cap: own.worker_usd, at: own.worker_warn_usd })
  }
  if (wf) {
    const s = spent(wf)
    limits.push({ limit: 'workflow_usd', subject: wf.id, used: s.usd, cap: b.workflow_usd }, { limit: 'workflow_agents', subject: wf.id, used: s.workers, cap: b.max_workers_per_workflow })
  }
  for (const l of nearLimits(limits, S.warned)) {
    await emit($, 'limit.warning', { workflow: wf?.id, step: live?.step, agent, agent_type: live?.type, role: live?.role, data: { limit: l.limit, used: l.used, cap: l.cap } })
    S.notes.set(agent, [...(S.notes.get(agent) ?? []), `[boss] limit warning: ${l.limit} is at ${Math.round(l.used * 100) / 100} of ${l.cap}. Finish and report before it runs out.`])
  }
}

/** "Still working": one line for each running agent at every tick. */
async function progress($) {
  const now = Date.now()
  const listed = await $.agent.list().catch(() => undefined)
  for (const live of [...S.agents.values()]) {
    if (live.status !== 'running') continue
    // silent for an agent that died without a report: the engine no longer runs it, or it is twice past its time limit
    if (listed && !listed.some((a: { id: string; status: string }) => a.id === live.id && !['completed', 'failed', 'killed', 'idle'].includes(a.status))) continue
    if (live.deadline && now - live.started > 2 * (live.deadline - live.started)) continue
    const elapsed = now - live.started
    const share = (x: number) => Math.round(x * 100) / 100
    await emit($, 'worker.progress', {
      workflow: live.workflow, step: live.step, agent: live.id, agent_type: live.type, role: live.role,
      data: {
        elapsed_ms: elapsed, idle_ms: now - (live.lastActive ?? live.started), tools: live.toolCount ?? 0, cost_usd: live.usd,
        time_share: live.deadline ? share(elapsed / (live.deadline - live.started)) : undefined,
        cost_share: S.policy && limitsOf(S.policy, live.type).worker_usd ? share(live.usd / limitsOf(S.policy, live.type).worker_usd) : undefined,
      },
    })
    await checkLimits($, live, await getWf($, live.workflow), live.id)
  }
}

async function noteLoop($, agent: string, live: Live | undefined, e: Record<string, unknown>) {
  const tool = String(e.tool)
  const hash = inputHash(e)
  const state = S.loops.get(agent) ?? { recent: [], flagged: new Set<string>() }
  S.loops.set(agent, state)
  const count = loopStep(state, `${tool}:${hash}`)
  if (count) await emit($, 'loop.detected', { workflow: live?.workflow ?? S.active, step: live?.step, agent, agent_type: live?.type, role: live?.role, data: { tool, count, input_hash: hash } })
}

async function fileState($, path: string) {
  const s = await $.fs.stat(path).catch(() => undefined)
  return s ? { kind: s.kind, print: `${s.mtimeMs}:${s.size}:${s.version ?? ''}` } : undefined
}

/** The files a command may write, with how each looks before it runs. */
async function bashBefore($, agentId: string | undefined, command: string) {
  const own = agentId ? (await $.agent.list().catch(() => [])).find((a) => a.id === agentId)?.cwd : undefined
  const cwd = own ?? (await $.session.cwd().catch(() => S.root))
  const home = await $.env.get('HOME').catch(() => undefined)
  const before = new Map<string, string | undefined>()
  for (const t of bashTargets(command, String(cwd), home as string | undefined)) {
    const into = t.sources && (await fileState($, t.path))?.kind === 'dir'
    const paths = into ? t.sources!.map((s) => absPath(`${t.path}/${s.replace(/\/+$/, '').split('/').pop()}`, undefined, undefined)) : [t.path]
    for (const p of paths) if (p) before.set(p, (await fileState($, p))?.print)
  }
  return before
}

/** One provenance row and its artifact.created event. */
async function addArtifact($, wf: Workflow, live: Live | undefined, path: string, tool: string, extra: { bytes?: number; outside_write_path?: true }) {
  const row = { ts: new Date().toISOString(), path, workflow: wf.id, step: live?.step, agent: live?.id ?? 'boss', agent_type: live?.type ?? 'boss', model: live?.model ?? S.policy?.main.model, effort: live?.effort ?? S.policy?.main.effort, tool, ...extra, policy_version: S.policy?.version }
  const loaded = S.ledgers.get(wf.id) ?? parseLedger(await readOr($, `${wfDir(wf.id)}/artifacts.jsonl`))
  const rows = S.ledgers.get(wf.id) ?? loaded
  rows.push(JSON.stringify(row))
  S.ledgers.set(wf.id, rows)
  await $.fs.write(`${wfDir(wf.id)}/artifacts.jsonl`, rows.join('\n') + '\n')
  await emit($, 'artifact.created', { workflow: wf.id, step: live?.step, agent: row.agent, agent_type: row.agent_type, role: live?.role ?? 'boss', model: row.model, data: { path, tool, ...extra } })
}

// ---- KPIs ---------------------------------------------------------------------------------------

async function recentEvents($, days: number): Promise<FactoryEvent[]> {
  await flush($)
  const dir = `${memDir()}/events`
  if (!(await $.fs.exists(dir))) return []
  const cutoff = dayOf(new Date(Date.now() - (days - 1) * 86_400_000))
  const out: FactoryEvent[] = []
  for (const d of await $.fs.list(dir)) {
    if (d.kind !== 'dir' || d.name < cutoff) continue
    for (const f of await $.fs.list(`${dir}/${d.name}`)) {
      if (f.kind === 'file' && f.name.endsWith('.jsonl')) out.push(...parseLines(await readOr($, `${dir}/${d.name}/${f.name}`)))
    }
  }
  return out.sort((a, b) => a.ts.localeCompare(b.ts))
}

async function refreshBoard($): Promise<BossBoard> {
  const events = await recentEvents($, S.boardDays)
  const k = computeKpis(events, 10)
  const cards = [overviewCard(k)]
  for (const wf of (await listWorkflows($)).filter((w) => w.status === 'active' || w.status === 'waiting_user').slice(0, 3)) cards.push(workflowCard(wf))
  cards.push(costCard(k), workersCard(k), policyCard(k), failuresCard(k), healthCard(k))
  const board: BossBoard = { updated: new Date().toISOString(), days: S.boardDays, cards, feed: k.recent.map((r) => ({ ts: r.ts, text: r.text })) }
  await update($, boardAtom, () => board)
  await $.fs.write(`${memDir()}/kpi/latest.json`, JSON.stringify({ ...board, kpis: k }, null, 2) + '\n')
  return board
}

// The live strip under every chat card: redrawn by the 5 s clock and each usage reading.
async function refreshLive($) {
  const wf = await getWf($, S.active)
  const mine = S.todayLines
  const live: BossLive = {
    updated: new Date().toISOString(),
    agents: wf ? spent(wf).workers : mine.filter((e) => e.type === 'worker.started').length,
    maxAgents: S.policy?.budgets.max_workers_per_workflow ?? 0,
    scope: wf ? 'workflow' : 'session',
    running: [...S.agents.values()].filter((a) => a.status === 'running').length,
    limits: S.budget.limits,
    context: S.budget.context,
    plugins: pluginUses(mine).slice(0, 8),
    activity: activity(mine, Date.now()),
  }
  const key = JSON.stringify({ ...live, updated: '' })
  if (key === S.liveKey) return
  S.liveKey = key
  await update($, liveAtom, () => live)
}

// ---- catalog ------------------------------------------------------------------------------------

async function catalogText($): Promise<string> {
  const market = parseMarketplace((await readOr($, `${S.root}/.claude-plugin/marketplace.json`)) ?? '{}')
  let enabled: Record<string, boolean> = {}
  try {
    enabled = JSON.parse((await readOr($, `${S.root}/.claude/settings.json`)) ?? '{}').enabledPlugins ?? {}
  } catch {
    // unreadable settings: every plugin shows as enabled
  }
  const plugins: PluginListing[] = []
  for (const m of market) {
    const dir = `${S.root}/${m.source.replace(/^\.\//, '')}`
    const on = Object.keys(enabled).length === 0 || Object.entries(enabled).some(([k, v]) => v && k.split('@')[0] === m.name)
    const made = S.manifests[m.name]
    const listing: PluginListing = { name: m.name, description: m.description, enabled: on, agents: [], skills: [], leads: made?.leads, capabilities: made && Object.keys(made.capabilities), problem: S.pluginProblems[m.name] }
    if (await $.fs.exists(`${dir}/agents`)) {
      for (const f of await $.fs.list(`${dir}/agents`)) {
        if (f.kind !== 'file' || !f.name.endsWith('.md')) continue
        const fm = frontmatter((await readOr($, `${dir}/agents/${f.name}`)) ?? '')
        listing.agents.push({ name: fm.name || f.name.replace(/\.md$/, ''), description: fm.description ?? '', model: fm.model })
      }
    }
    if (await $.fs.exists(`${dir}/skills`)) {
      for (const d of await $.fs.list(`${dir}/skills`)) {
        if (d.kind !== 'dir') continue
        const fm = frontmatter((await readOr($, `${dir}/skills/${d.name}/SKILL.md`)) ?? '')
        listing.skills.push({ name: fm.name || d.name, description: fm.description ?? '' })
      }
    }
    plugins.push(listing)
  }
  // a problem of a plugin the marketplace no longer lists still shows
  const lost = Object.entries(S.pluginProblems).filter(([n]) => !plugins.some((p) => p.name === n)).map(([, v]) => `PROBLEM: ${v}\n`)
  return lost.join('') + renderCatalog(plugins, S.policy)
}

// ---- drawing ------------------------------------------------------------------------------------

const TONE: Record<string, string> = { success: 'success', error: 'error', warning: 'warning', subtle: 'inactive', claude: 'claude' }
const LIMIT_LABEL: Record<string, string> = { five_hour: 'session limit', seven_day: 'weekly limit', spend_limit: 'spend limit' }
const levelTone = (share: number) => (share >= 0.8 ? 'error' : share >= 0.5 ? 'warning' : 'success')
const clamp01 = (x: number) => Math.max(0, Math.min(1, Number.isFinite(x) ? x : 0))

/** A level bar that fills the room it gets (the skill's meter: a colored Box inside a track). */
function meter($, e, share: number, color: string) {
  const { Box } = $.ui.resolve(e)
  const term = e.surface === 'terminal'
  const tall = term ? 1 : 0.3 // not `h`: that name is the JSX factory
  return (
    <Box flexGrow={1} minWidth={6} height={tall} backgroundColor={term ? 'userMessageBackground' : 'promptBorder'}>
      <Box width={`${Math.round(clamp01(share) * 100)}%`} height={tall} backgroundColor={color} />
    </Box>
  )
}

/**
 * One row: a label column of one width for the whole card, then a meter (when the row has a share)
 * and the value at the right edge. A card with long labels (failure reasons) gives the label the room.
 */
function drawRow($, e, r: BossRow, labelW: number | undefined) {
  const { Box, Text } = $.ui.resolve(e)
  const color = r.tone ? TONE[r.tone] : undefined
  return (
    <Box flexDirection="row" gap={1} alignItems="center">
      <Box width={labelW} flexGrow={labelW ? 0 : 1} flexShrink={labelW ? 0 : 1}>
        <Text dimColor wrap="truncate-end">{r.label}</Text>
      </Box>
      {r.share !== undefined ? meter($, e, r.share, color ?? 'claude') : null}
      <Box flexGrow={labelW && r.share === undefined ? 1 : 0} flexShrink={labelW && r.share === undefined ? 1 : 0} justifyContent="flex-end">
        <Text color={color} wrap="truncate-end">{r.value}</Text>
      </Box>
    </Box>
  )
}

function labelWidth(rows: BossRow[]): number | undefined {
  const longest = Math.max(0, ...rows.map((r) => r.label.length))
  return longest > 24 ? undefined : Math.max(10, longest + 1)
}

/** A card's title, rows and foot, with no frame. */
function drawBody($, e, card: BossCard) {
  const { Box, Text } = $.ui.resolve(e)
  const w = labelWidth(card.rows)
  return (
    <Box flexDirection="column">
      <Box flexDirection="row" justifyContent="space-between" gap={1}>
        <Text bold wrap="truncate-end">{card.title}</Text>
        <Text dimColor>{card.kind.toUpperCase()}</Text>
      </Box>
      {card.rows.map((r) => drawRow($, e, r, w))}
      {card.foot ? <Text dimColor wrap="truncate-end">{card.foot}</Text> : null}
    </Box>
  )
}

/** A framed card, for the board pane. */
function drawCard($, e, card: BossCard, width?: number | string) {
  const { Box } = $.ui.resolve(e)
  return (
    <Box flexDirection="column" borderStyle="round" borderColor="claude" paddingX={1} width={width ?? '100%'}>
      {drawBody($, e, card)}
    </Box>
  )
}

/** The live strip: agent budget, usage limits, context, activity chart and the plugins this chat used. */
function drawLive($, e, live: BossLive) {
  const ui = $.ui.resolve(e)
  const { Box, Text } = ui
  const Svg = (ui as { Svg?: typeof ui.Box }).Svg
  const agentShare = live.maxAgents ? live.agents / live.maxAgents : 0
  const rows: BossRow[] = [
    { label: `agents · ${live.scope === 'workflow' ? 'workflow' : 'chat'}`, value: `${live.agents}/${live.maxAgents || '?'}  ${live.running} running`, share: agentShare, tone: levelTone(agentShare) as BossRow['tone'] },
    ...live.limits.map((l) => ({ label: LIMIT_LABEL[l.kind] ?? l.kind, value: `${Math.round(l.percent)}%`, share: l.percent / 100, tone: levelTone(l.percent / 100) as BossRow['tone'] })),
    ...(live.context !== undefined ? [{ label: 'context', value: `${Math.round(live.context)}%`, share: live.context / 100, tone: levelTone(live.context / 100) as BossRow['tone'] }] : []),
  ]
  if (!live.limits.length) rows.push({ label: 'session limit', value: 'no reading yet', tone: 'subtle' })
  const w = labelWidth(rows)
  const total = live.activity.reduce((a, b) => a + b, 0)
  return (
    <Box flexDirection="column">
      <Box flexDirection="row" justifyContent="space-between" gap={1}>
        <Text bold color="claude">BUDGET</Text>
        <Text color="success">● live {live.updated.slice(11, 19)}</Text>
      </Box>
      {rows.map((r) => drawRow($, e, r, w))}
      <Box flexDirection="row" justifyContent="space-between" gap={1}>
        <Text bold color="claude">ACTIVITY · 30 min</Text>
        <Text dimColor>{total} events</Text>
      </Box>
      {Svg && e.surface !== 'terminal'
        ? <Svg source={activitySvg(live.activity)} alt={`Activity: ${total} events in the last 30 minutes`} />
        : <Box mono><Text color="claude" wrap="truncate-start">{spark(live.activity)}</Text></Box>}
      <Text bold color="claude">PLUGINS USED IN THIS CHAT</Text>
      <Text wrap="wrap" dimColor={!live.plugins.length}>
        {live.plugins.length ? live.plugins.map((p) => `${p.name} ×${p.calls}`).join('  ·  ') : 'none yet'}
      </Text>
    </Box>
  )
}

const OTHER_CARDS = (kind: string) => `more cards: ${CARD_KINDS.filter((k) => k !== kind).join(' · ')} — ask "show the help card" · /sage-board`

// ---- tools --------------------------------------------------------------------------------------

const TOOLS: { name: string; description: string; inputSchema?: Record<string, unknown> }[] = [
  { name: 'catalog', description: 'Every installed plugin with its leads, capabilities, problems, agents (role, model, effort) and skills, plus the routing table. Read it before planning.' },
  {
    name: 'workflow_start',
    description: 'Start a workflow: goal, done_when (1-6 checks: the scope gate), steps (id, title, owner scope). It becomes the active workflow; every brief starts with "workflow: <id>  step: <step>".',
    inputSchema: {
      type: 'object', required: ['goal', 'done_when', 'steps'],
      properties: {
        goal: { type: 'string' }, project: { type: 'string' },
        done_when: { type: 'array', items: { type: 'string' } },
        steps: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, title: { type: 'string' }, owner: { type: 'string' } } } },
      },
    },
  },
  {
    name: 'step',
    description: 'Record a step of the active workflow: status pending|running|done|failed|skipped, artifacts (paths), verified_by (a checker agent id from its report line, or "user"; required for done), reason (required for failed), next (the next action).',
    inputSchema: {
      type: 'object', required: ['step', 'status'],
      properties: {
        step: { type: 'string' }, status: { type: 'string', enum: ['pending', 'running', 'done', 'failed', 'skipped'] },
        artifacts: { type: 'array', items: { type: 'string' } }, verified_by: { type: 'string' }, reason: { type: 'string' }, next: { type: 'string' },
      },
    },
  },
  { name: 'add_step', description: 'Add a step to the active workflow (id, title, owner).', inputSchema: { type: 'object', properties: { id: { type: 'string' }, title: { type: 'string' }, owner: { type: 'string' } } } },
  { name: 'workflow_complete', description: 'Complete the active workflow. Refused unless every step is verified done or skipped.' },
  { name: 'workflow_fail', description: 'Fail the active workflow with a reason (goes to failure memory).', inputSchema: { type: 'object', required: ['reason'], properties: { reason: { type: 'string' } } } },
  { name: 'cancel', description: 'Cancel a workflow (default: the active one). Every further spawn and tool call of its agents is denied, so they stop and report.', inputSchema: { type: 'object', properties: { workflow: { type: 'string' }, reason: { type: 'string' } } } },
  { name: 'approval', description: 'Record a question for the user (scope, money, compliance) and mark the workflow waiting; then ask the user in chat. With "answer": record the answer and resume.', inputSchema: { type: 'object', properties: { question: { type: 'string' }, answer: { type: 'string' } } } },
  { name: 'status', description: 'The active workflow\'s resume block, or the list of workflows. With "resume": make that workflow active in this session.', inputSchema: { type: 'object', properties: { resume: { type: 'string' } } } },
  { name: 'where', description: 'Project card: the project, its local repo paths, open decisions. Omit "project" to resolve from the working directory.', inputSchema: { type: 'object', properties: { project: { type: 'string' } } } },
  { name: 'projects', description: 'Every registered project with status and local repo paths.' },
  { name: 'run_status', description: 'Builder ledger: each in-progress or blocked ticket, the step it reached (from the files and git on disk), fix loops, claims, and the next action. Use it to resume a build.', inputSchema: { type: 'object', properties: { project: { type: 'string' } } } },
  { name: 'run_update', description: 'Record the research run state of one project (stage 0-6, step, next action, status active|waiting_keshav|done, waiting questions). The mod keeps it across compaction and puts it into every prompt.', inputSchema: { type: 'object', required: ['project', 'fields'], properties: { project: { type: 'string' }, fields: { type: 'object' } } } },
  { name: 'ticket_update', description: 'Change one ticket file (status, branch, pr, issue) in context/<p>/epic/<E>/tickets/ with one locked write. Use it instead of editing ticket frontmatter during a build.', inputSchema: { type: 'object', required: ['project', 'ticket', 'fields'], properties: { project: { type: 'string' }, ticket: { type: 'string' }, fields: { type: 'object' } } } },
  { name: 'kpi', description: `Show a KPI card in the chat: ${CARD_KINDS.join(' | ')}. Numbers come from memory/events.`, inputSchema: { type: 'object', properties: { card: { type: 'string', enum: [...CARD_KINDS] }, workflow: { type: 'string' } } } },
]

export const register: Register = (on, options) => {
  S.enforceMain = options?.enforce_main !== false
  S.bossMode = options?.boss_mode !== false
  S.boardDays = Math.max(1, Number(options?.board_days ?? 7))
  S.progressMs = Math.max(1, Number(options?.progress_seconds ?? 60)) * 1000
  S.rootOption = String(options?.sage_root || '').replace(/\/$/, '')
  S.guardContext = Number(options?.guard_context_percent ?? 50)
  S.guardWindow = Number(options?.guard_window_percent ?? 90)

  on('session.start', async ($, e, next) => {
    S.session = String(await $.session.id())
    S.root = S.rootOption || String($.plugin.root).replace(/\/plugins\/[^/]+\/?$/, '')
    await loadPolicy($, true)
    const saved = await $.store.get(`active:${S.session}`)
    S.active = typeof saved === 'string' ? saved : undefined
    for (const t of TOOLS) await $.tool.register(t)
    await $.command.register({ name: 'sage-board', description: 'Open the sage KPI board pane' })
    $.clock.every(5_000, async () => {
      await flush($)
      await refreshLive($)
    })
    $.clock.every(30_000, () => sweepTimeouts($))
    S.progress?.cancel()
    S.progress = $.clock.every(S.progressMs, () => progress($).catch(() => {}))
    $.clock.every(60_000, () => refreshBoard($))
    // State files go to main through a PR that merges itself; the script holds the lock and the interval.
    $.clock.every(60_000, () => syncState($, 15))
    if (S.policyError) $.ui.toast(`boss: ${S.policyError}. Policy is not enforced.`)
    else if (pluginWarning()) $.ui.toast(`boss: ${pluginWarning()}`)
    await refreshBand($)
    return next(e)
  })

  // The boss persona: a system section in every main-loop request.
  on('prompt.compose', async ($, e, next) => {
    const r = await next(e)
    if (!S.bossMode) return r
    return { ...r, sections: [...r.sections, { id: 'boss', text: BOSS_SECTION, scope: 'session' as const }] }
  })

  // The active workflow and the failure memory in the first message's context.
  on('prompt.context', async ($, e, next) => {
    const blocks = [...e.blocks, { name: 'project', text: await contextFor($, ctxDir(), await $.session.cwd()) }]
    const runs = await runsText($, ctxDir())
    if (runs && !runs.startsWith('No unfinished')) blocks.push({ name: 'builder-runs', text: runs })
    const research = runBlock(await loadRuns($, ctxDir()))
    if (research) blocks.push({ name: 'research-run', text: research })
    const guard = budgetGuard(S.budget, S.guardContext, S.guardWindow)
    if (guard) blocks.push({ name: 'budget-guard', text: guard })
    const wf = await getWf($, S.active)
    if (wf) blocks.push({ name: 'boss-workflow', text: resumeBlock(wf) })
    else {
      const open = (await listWorkflows($)).filter((w) => w.status === 'active' || w.status === 'waiting_user').slice(0, 5)
      if (open.length) blocks.push({ name: 'boss-unfinished', text: `Unfinished workflows (resume with mcp__boss__status {resume}):\n${open.map((w) => `- ${w.id} (${w.status}): ${w.goal.slice(0, 80)} — next: ${w.next ?? '-'}`).join('\n')}` })
    }
    const fails = ((await readOr($, `${memDir()}/failures.jsonl`)) ?? '').trim().split('\n').filter(Boolean).slice(-5)
    const lines = fails.map((l) => {
      try {
        const f = JSON.parse(l)
        return `- ${f.agent_type ?? f.type}: ${f.reason}`
      } catch {
        return ''
      }
    }).filter(Boolean)
    if (lines.length) blocks.push({ name: 'boss-failures', text: `Last failures (avoid repeating them):\n${lines.join('\n')}` })
    if (S.policyError) blocks.push({ name: 'boss-policy', text: `WARNING: ${S.policyError}. Spawns and tool calls run without policy checks until it is fixed.` })
    else if (pluginWarning()) blocks.push({ name: 'boss-policy', text: `WARNING: ${pluginWarning()}. The last good manifest is used; with none, no agent of that plugin is started.` })
    return next({ ...e, blocks })
  })

  // Compaction keeps the workflow, builder and research run state word for word.
  on('session.compact', async ($, e, next) => {
    const parts: string[] = []
    const wf = await getWf($, S.active)
    if (wf) parts.push(`Keep this workflow state word for word, then continue its NEXT action:\n${resumeBlock(wf)}`)
    const runs = await runsText($, ctxDir())
    if (runs && !runs.startsWith('No unfinished')) parts.push(`Keep this builder run state word for word in the summary:\n${runs}`)
    const research = runBlock(await loadRuns($, ctxDir()))
    if (research) parts.push(`Keep this research run state word for word in the summary:\n${research}`)
    if (!parts.length) return next(e)
    const keep = parts.join('\n\n')
    return next({ ...e, instructions: e.instructions ? `${e.instructions}\n\n${keep}` : keep })
  })

  // Budget readings for the guard: main-loop context fill and the highest usage window. During an
  // active research run or workflow, compact the main loop past the guard; the run continues.
  on('session.measure', async ($, e, next) => {
    S.budget.context = e.context?.percent
    S.budget.window = Math.max(0, ...(e.rateLimits ?? []).map((r) => r.percentUsed ?? 0))
    S.budget.limits = (e.rateLimits ?? []).map((r) => ({ kind: String(r.kind), percent: Number(r.percentUsed ?? 0) }))
    await refreshLive($).catch(() => {})
    const runs = await loadRuns($, ctxDir())
    const active = runs.some((r) => r.status === 'active') || Boolean(S.active)
    const now = Date.now()
    if (shouldCompact(S.budget.context, S.guardContext, active, S.lastCompact, now)) {
      S.lastCompact = now
      const wf = await getWf($, S.active)
      const keep = [wf ? resumeBlock(wf) : '', runBlock(runs) ?? ''].filter(Boolean).join('\n\n')
      $.session.compact({ instructions: `Keep this run state word for word, then continue its next action:\n${keep}` }).catch(() => {})
    }
    return next(e)
  })

  // ---- spawn policy -----------------------------------------------------------------------------

  // A broken policy check lets the spawn through (fail open) and the context block warns the boss.
  on('agent.spawn', async ($, e, next) => {
    const type = String(e.subagentType)
    // The builder ledger first: one ticket per builder agent, claims, fresh reports before the verifier.
    if (type.startsWith('builder:') && !e.resume) {
      const l = await ledgerSpawn($, ctxDir(), e)
      if (l.deny) {
        await emit($, 'policy.denied', { agent_type: type, parent: e.parentAgentId, data: { rule: 'ledger', target: 'spawn', reason: String(l.deny).slice(0, 160) } })
        return { deny: l.deny }
      }
    }
    const p = await loadPolicy($)
    const versions = { prompt_version: await promptVersion($, type), brief_hash: shortHash(String(e.prompt ?? '')) }
    // a resume skips decideSpawn, so a blocked plugin is refused here too
    const why = p && e.resume ? blockedReason(p, type) : undefined
    if (why) return { deny: `${type} is not resumed: ${why}.` }
    if (!p || e.fork || e.resume) {
      const asked = Date.now()
      const r = await next(e)
      const id = r && 'agentId' in r ? r.agentId : e.resume?.agentId
      if (id && !e.resume) S.spawnedAt.set(id, asked)
      await emit($, 'worker.started', { agent: id, agent_type: type, parent: e.parentAgentId, model: r && 'model' in r ? r.model : undefined, data: { fork: e.fork || undefined, resume: e.resume ? true : undefined, no_policy: !p || undefined, description: String(e.description ?? '').slice(0, 80), ...versions } })
      return r
    }
    const brief = parseBrief(String(e.prompt ?? ''))
    const parentLive = e.parentAgentId ? S.agents.get(e.parentAgentId) ?? (await rehydrate($, p, e.parentAgentId, brief.workflow ?? S.active)) : undefined
    const parent = parentLive?.resolved ?? (e.parentAgentId ? resolveAgent(p, 'unknown-parent') : bossAsParent(p))
    const wf = await getWf($, brief.workflow ?? parentLive?.workflow ?? S.active)
    const step = brief.step ?? parentLive?.step
    const attempt = Math.max(brief.attempt ?? 1, priorAttempts(wf, step, type, e.parentAgentId) + 1)
    const parentKey = e.parentAgentId ?? 'boss'
    const running = [...S.agents.values()].filter((a) => a.status === 'running' && (a.parent ?? 'boss') === parentKey).length
    const want = { model: brief.model ?? e.model, effort: brief.effort }
    // a lint that throws refuses and warns nothing: the spawn goes on
    const lint = await lintBrief($, type, String(e.prompt ?? ''), attempt).catch(() => undefined)
    const d = decideSpawn(p, {
      child: type, parent, parentDepth: parentLive?.depth ?? 0, runningChildren: running, attempt,
      want, gaps: briefGaps(p.brief_required, String(e.prompt ?? ''), want),
      faults: lint?.refuse.map((f) => f.message),
      workflow: wf ? { status: wf.status, ...spent(wf) } : undefined,
    })
    if ('deny' in d) {
      await emit($, 'policy.denied', { workflow: wf?.id, step, agent_type: type, parent: e.parentAgentId, data: { rule: d.deny.rule, target: 'spawn', reason: d.deny.reason.slice(0, 160) } })
      if (d.deny.rule === 'budget' && wf) await emit($, 'budget.exceeded', { workflow: wf.id, data: { cap: 'workflow_usd', value: spent(wf).usd } })
      const handoff = wf && ['budget', 'worker-cap'].includes(d.deny.rule) ? `\nThe boss gives the user this prompt for a new chat, word for word:\n${handoffPrompt(wf)}` : ''
      return { deny: d.deny.reason + handoff }
    }
    const asked = Date.now()
    const r = await next(d.model ? { ...e, model: d.model } : e)
    const id = r && 'agentId' in r ? r.agentId : undefined
    if (!id) return r
    S.spawnedAt.set(id, asked)
    const now = Date.now()
    const live: Live = {
      id, type, role: d.role, parent: e.parentAgentId, depth: d.depth, model: d.model ?? ('model' in r ? r.model : undefined), effort: d.effort,
      step, attempt, started: now, deadline: d.deadlineMin ? now + d.deadlineMin * 60_000 : undefined, status: 'running', usd: 0, tokens: 0,
      workflow: wf?.id, resolved: resolveAgent(p, type),
    }
    S.agents.set(id, live)
    if (wf) {
      const rec: AgentRec = { id, type, role: live.role, parent: live.parent, depth: live.depth, model: live.model, effort: live.effort, step, attempt, started: now, deadline: live.deadline, status: 'running', usd: 0, tokens: 0 }
      const steps = wf.steps.map((s) => (s.id === step && s.status === 'pending' ? { ...s, status: 'running' as StepStatus } : s))
      putWf({ ...wf, steps, agents: { ...wf.agents, [id]: rec }, updated: new Date(now).toISOString() })
    }
    const base = { workflow: wf?.id, step, agent: id, agent_type: type, role: d.role, parent: e.parentAgentId, model: live.model, effort: d.effort }
    const warnings = lint && !BUILT_IN.includes(type) ? lint.warn : undefined
    await emit($, 'worker.started', { ...base, data: { brief_warnings: warnings && { count: warnings.length, names: warnings.map((w) => w.rule) }, attempt, route: d.route, asked_model: brief.model ?? e.model, asked_effort: brief.effort, deadline: live.deadline ? new Date(live.deadline).toISOString() : undefined, description: String(e.description ?? '').slice(0, 80), ...versions } })
    if (warnings?.length) {
      await emit($, 'brief.warned', { ...base, data: { count: warnings.length, warnings: warnings.map((w) => w.rule) } })
      // the parent reads it with its next tool result, as a limit warning
      S.notes.set(parentKey, [...(S.notes.get(parentKey) ?? []), `[boss] the brief for ${type} (${id}) has warnings; fix them in your next brief:\n${warnings.map((w) => `- ${w.rule}: ${w.message}`).join('\n')}`])
    }
    if (wf) {
      try {
        // local only (.gitignore)
        await $.fs.write(`${wfDir(wf.id)}/briefs/${id}.md`, redactCut(String(e.prompt ?? '')))
      } catch {
        // the brief_hash of worker.started still names the prompt
      }
    }
    if (isChecker(type, d.role)) await emit($, 'check.started', { ...base, data: { checked_step: step } })
    if (d.escalated) await emit($, 'worker.retry', { ...base, data: { attempt, escalated_model: d.model } })
    if (wf) await checkLimits($, undefined, S.workflows.get(wf.id), e.parentAgentId ?? 'boss')
    await refreshBand($)
    return r
  }).catch(async ($, e, next) => {
    await traceHookError($, 'agent.spawn', e, next.error)
    return next(e)
  })

  // ---- model requests: tier enforcement and cost ------------------------------------------------

  on('turn.step', async function* ($, e, next) {
    const live = e.agentId ? S.agents.get(e.agentId) : undefined
    let step = e
    if (live) {
      if (live.model && !String(e.model).includes(live.model)) step = { ...step, model: live.model }
      if (live.effort && e.effort !== undefined && e.effort !== live.effort) step = { ...step, effort: live.effort as typeof e.effort }
    } else if (!e.agentId && S.enforceMain && S.policy) {
      if (S.policy.main.model && !String(e.model).includes(S.policy.main.model)) step = { ...step, model: S.policy.main.model }
      if (S.policy.main.effort && e.effort !== undefined && e.effort !== S.policy.main.effort) step = { ...step, effort: S.policy.main.effort }
    }
    const call = `c-${Date.now().toString(36)}-${++S.seq}`
    const t0 = Date.now()
    if (live) live.lastActive = t0
    const who = {
      workflow: live?.workflow ?? (e.agentId ? undefined : S.active), step: live?.step, agent: live?.id ?? e.agentId ?? 'boss', agent_type: live?.type ?? (e.agentId ? undefined : 'boss'), role: live?.role ?? (e.agentId ? undefined : 'boss'),
      model: String(step.model), effort: step.effort === undefined ? undefined : String(step.effort),
    }
    // each request logs exactly one of model.called or model.failed; logging never reaches the caller
    const failedCall = async (error: unknown) => {
      try {
        await emit($, 'model.failed', { ...who, data: { call, duration_ms: Date.now() - t0, error: errorText(error) } })
      } catch {}
    }
    let r
    let settled = false
    try {
      // pass the stream through and note which tool calls this request asked for, as they stream
      const stream = next(step)
      const inner = stream[Symbol.asyncIterator]()
      r = yield* ({
        [Symbol.asyncIterator]: () => ({
          next: async (v?: unknown) => {
            const it = await inner.next(v as never)
            if (!it.done && it.value?.kind === 'tool') S.calls.set(it.value.id, call)
            return it
          },
          return: async (v?: unknown) => (await inner.return?.(v as never)) ?? { done: true as const, value: v as never },
          throw: async (err?: unknown) => {
            if (inner.throw) return inner.throw(err)
            throw err
          },
        }),
      } as unknown as typeof stream)
      settled = true
    } catch (err) {
      settled = true
      await failedCall(err)
      throw err
    } finally {
      // the caller stopped reading: neither branch above ran
      if (!settled) await failedCall('the stream was stopped before it ended')
    }
    try {
      if (live) live.lastActive = Date.now()
      const at = e.agentId ? S.spawnedAt.get(e.agentId) : undefined
      if (at !== undefined) S.spawnedAt.delete(e.agentId!)
      if (r && r.stopReason === null && !r.usage) {
        await failedCall('no response: the request failed or was interrupted')
        return r
      }
      const usage = usageOfStep(r as unknown as { usage?: Record<string, number> })
      const callUsd = usage && S.policy ? usdOf(S.policy.prices, String(step.model), usage) : undefined
      // usd and tokens sit in data under other names, so the KPI sums (worker events) do not count them twice
      await emit($, 'model.called', {
        ...who,
        data: { call, duration_ms: Date.now() - t0, wait_ms: at === undefined ? undefined : t0 - at, asked_model: step.model !== e.model ? String(e.model) : undefined, asked_effort: step.effort !== e.effort ? String(e.effort) : undefined, input: usage?.input, output: usage?.output, cache_read: usage?.cacheRead, cost_usd: callUsd },
      })
      if (usage && S.policy) {
        const usd = callUsd ?? 0
        const wf = await getWf($, live?.workflow ?? (e.agentId ? undefined : S.active))
        if (live) {
          live.usd += usd
          live.tokens += totalTokens(usage)
          if (!live.overBudget && live.usd >= limitsOf(S.policy, live.type).worker_usd) {
            live.overBudget = true
            await emit($, 'budget.exceeded', { workflow: live.workflow, agent: live.id, agent_type: live.type, data: { cap: 'worker_usd', value: live.usd } })
          }
        } else if (!e.agentId) S.bossUsd += usd
        if (wf && wf.status !== 'done') {
          const rec = live ? wf.agents[live.id] : undefined
          const agents = rec && live ? { ...wf.agents, [rec.id]: { ...rec, usd: live.usd, tokens: live.tokens } } : wf.agents
          putWf({ ...wf, usd: wf.usd + usd, agents })
        }
        await checkLimits($, live, wf && S.workflows.get(wf.id), e.agentId ?? 'boss')
      }
    } catch {}
    return r
  })

  // ---- tool calls: permissions, deadlines, cancel, provenance -----------------------------------

  // A broken check lets the call through (fail open); denials are judged before next runs.
  on('tool.call', async ($, e, next) => {
    const tool = String(e.tool)
    const live = e.agentId ? S.agents.get(e.agentId) : undefined
    const who = { step: live?.step, agent: live?.id ?? e.agentId ?? 'boss', agent_type: live?.type ?? (e.agentId ? undefined : 'boss'), role: live?.role ?? (e.agentId ? undefined : 'boss') }
    const call = S.calls.get(String(e.tool_use_id))
    S.calls.delete(String(e.tool_use_id))
    const agent = e.agentId ?? 'boss'
    if (live) {
      live.toolCount = (live.toolCount ?? 0) + 1
      live.lastActive = Date.now()
    }
    // observing must not throw past here: the hook would fail open and skip the checks below
    await noteLoop($, agent, live, e as unknown as Record<string, unknown>).catch(() => {})
    await checkLimits($, live, await getWf($, live?.workflow ?? (e.agentId ? undefined : S.active)), agent).catch(() => {})
    // waiting limit warnings ride on the result, where only the model reads them
    const noted = <R,>(r: R): R => {
      const notes = S.notes.get(agent)
      if (!notes || !r || (r as { deny?: string }).deny !== undefined) return r
      S.notes.delete(agent)
      return { ...r, context: [...((r as { context?: string[] }).context ?? []), ...notes] }
    }
    // the tool itself, timed; a refusal, an error result and a throw are all recorded as failed
    const run = async (workflow: string | undefined, extra: Record<string, unknown> = {}) => {
      const t0 = Date.now()
      // a logging failure never fails the tool call
      const done = async (error?: string) => {
        if (live) live.lastActive = Date.now()
        await emit($, 'tool.called', { workflow, ...who, data: { tool, ok: error === undefined, call, duration_ms: Date.now() - t0, error, ...extra } }).catch(() => {})
      }
      let r
      try {
        r = await next(e)
      } catch (err) {
        await done(toolError(tool, err ?? 'threw'))
        throw err
      }
      const res = r as { isError?: boolean; deny?: string } | undefined
      await done(res?.deny !== undefined ? errorText(res.deny) : res?.isError ? toolError(tool, res) : undefined)
      return r
    }
    if (tool.startsWith('mcp__boss__')) return noted(await run(live?.workflow ?? S.active))
    const wf = await getWf($, live?.workflow ?? (e.agentId ? undefined : S.active))
    const input = e as unknown as Record<string, unknown>
    const path = String(input.file_path ?? input.notebook_path ?? '') || undefined
    if (live && S.policy) {
      const d = decideTool({ agent: live.resolved, tool, path, root: S.root, workflow: live.workflow, cancelled: wf?.status === 'cancelled', now: Date.now(), deadline: live.deadline })
      const over = live.overBudget && !d.deny ? { rule: 'budget', reason: `Your budget ($${limitsOf(S.policy, live.type).worker_usd}) is spent. Stop calling tools and reply now with what you have.` } : undefined
      const deny = d.deny ?? over
      if (deny) {
        if (d.timedOut && !live.timedOut) {
          live.timedOut = true
          await emit($, 'worker.time_out', { workflow: live.workflow, step: live.step, agent: live.id, agent_type: live.type, role: live.role, data: { deadline: new Date(live.deadline ?? 0).toISOString() } })
        }
        await emit($, 'policy.denied', { workflow: live.workflow, step: live.step, agent: live.id, agent_type: live.type, role: live.role, data: { rule: deny.rule, target: tool, path: path ? relPath(path, S.root) : undefined } })
        return { deny: deny.reason }
      }
    }
    const before = tool === 'Bash' && wf ? await bashBefore($, e.agentId, String(input.command ?? '')).catch(() => undefined) : undefined
    const r = await run(wf?.id, { path: path ? relPath(path, S.root) : undefined, skill: tool === 'Skill' ? String(input.skill ?? '') || undefined : undefined })
    const ok = !(r && (('isError' in r && r.isError) || ('deny' in r && r.deny)))
    if (!wf) return noted(r)
    // a failed command may still have written, so the disk decides, not the exit status
    for (const [file, was] of before ?? []) {
      const now = await fileState($, file)
      if (now?.kind !== 'file' || now.print === was) continue
      const outside = live && outsideWrite(live.resolved.write, file, S.root, live.workflow)
      await addArtifact($, wf, live, relPath(file, S.root), 'Bash', outside ? { outside_write_path: true } : {})
    }
    if (ok && path && WRITE_TOOLS.includes(tool)) {
      const content = typeof input.content === 'string' ? input.content : undefined
      await addArtifact($, wf, live, relPath(path, S.root), tool, { bytes: content?.length })
    }
    return noted(r)
  }).catch(async ($, e, next) => {
    // after next(), a throw is most often the tool's own: the replay rethrows it, and it is already traced
    if (!next.called) await traceHookError($, 'tool.call', e, next.error)
    const r = await next(e)
    if (next.called) await traceHookError($, 'tool.call', e, next.error)
    return r
  })

  // ---- worker reports ---------------------------------------------------------------------------

  on('agent.report', async ($, e, next) => {
    const live = S.agents.get(e.agentId)
    if (!live) {
      const v = replyVerdict(e.text)
      const check = S.policy && isChecker(e.subagentType, resolveAgent(S.policy, e.subagentType).role) ? (e.status === 'completed' ? checkOutcome(e.text) : { outcome: 'blocked' as const, verdict: e.status }) : undefined
      const failed = e.status !== 'completed' || (v.kind === 'failed' && check?.outcome !== 'failed')
      if (check) await emit($, `check.${check.outcome}`, { agent: e.agentId, agent_type: e.subagentType, parent: e.parentAgentId, data: { verdict: check.verdict, defects: 'defects' in check ? check.defects : undefined } })
      await emit($, failed ? 'worker.failed' : 'worker.completed', { agent: e.agentId, agent_type: e.subagentType, parent: e.parentAgentId, data: failed ? { reason: `${e.status}: ${v.detail}`.slice(0, 160) } : { reply: v.detail } })
      return next(e)
    }
    const now = Date.now()
    S.spawnedAt.delete(live.id)
    S.loops.delete(live.id)
    S.notes.delete(live.id)
    const v = replyVerdict(e.text)
    const status = e.status === 'completed' ? (live.timedOut ? 'time_out' : 'completed') : e.status
    live.status = status as Live['status']
    live.ended = now
    // a checker that says FAIL did its own job: the check failed, not the worker
    const check = isChecker(live.type, live.role) ? (status === 'completed' ? checkOutcome(e.text) : { outcome: 'blocked' as const, verdict: status, defects: undefined }) : undefined
    const verdict = check?.outcome === 'failed' ? 'failed' : v.kind
    live.verdict = verdict
    const lines = String(e.text ?? '').split('\n').filter((l) => l.trim()).length
    const base = { workflow: live.workflow, step: live.step, agent: live.id, agent_type: live.type, role: live.role, parent: live.parent, model: live.model, effort: live.effort, usd: live.usd || undefined }
    const failed = status !== 'completed' || (v.kind === 'failed' && check?.outcome !== 'failed')
    if (failed) {
      const reason = status !== 'completed' ? `${status}${v.detail ? `: ${v.detail}` : ''}` : v.detail
      await emit($, 'worker.failed', { ...base, data: { reason, duration_ms: now - live.started, tokens: live.tokens } })
      await remember($, { type: 'worker.failed', workflow: live.workflow, step: live.step, agent_type: live.type, model: live.model, attempt: live.attempt, reason })
    } else {
      await emit($, 'worker.completed', { ...base, data: { duration_ms: now - live.started, tokens: live.tokens, reply: v.detail, claim_only: verdict === 'claim' || undefined, reply_lines: lines > 12 ? lines : undefined } })
    }
    if (check) {
      await emit($, `check.${check.outcome}`, { ...base, usd: undefined, data: { verdict: check.verdict, checked_step: live.step, defects: check.defects } })
      if (check.outcome === 'failed' && !failed) await remember($, { type: 'check.failed', workflow: live.workflow, step: live.step, agent_type: live.type, model: live.model, attempt: live.attempt, reason: v.detail })
    }
    const wf = await getWf($, live.workflow)
    if (wf) {
      const rec = wf.agents[live.id]
      if (rec) putWf({ ...wf, agents: { ...wf.agents, [live.id]: { ...rec, status: live.status, ended: now, verdict, usd: live.usd, tokens: live.tokens } } })
      await $.fs.write(`${wfDir(wf.id)}/reports/${live.id}.md`, `# ${live.type} (${live.status})\nstep: ${live.step ?? '-'}  attempt: ${live.attempt}  model: ${live.model ?? '-'}  cost: ${money(live.usd)}\n\n${e.text}\n`)
    }
    await refreshBand($)
    const r = await next(e)
    // The parent learns the agent id, so it can pass a checker's id to mcp__boss__step as verified_by.
    if (r && 'text' in r && typeof r.text === 'string' && live.workflow) return { ...r, text: `${r.text}\n\n[boss] agent ${live.id} (${live.type}) ${failed ? 'FAILED' : check?.outcome === 'failed' ? 'completed; check FAILED' : 'completed'}; cost ${money(live.usd)}.` }
    return r
  })

  // ---- boss tools -------------------------------------------------------------------------------

  on('tool.call', { tool: 'mcp__boss__catalog' }, async ($) => {
    await loadPolicy($)
    return result(await catalogText($))
  })

  on('tool.call', { tool: 'mcp__boss__workflow_start' }, async ($, e) => {
    const p = await loadPolicy($)
    const now = new Date()
    const id = newWorkflowId(now, Math.random())
    const input = e as unknown as { goal: string; project?: string; done_when?: string[]; steps?: { id?: string; title?: string; owner?: string }[] }
    const wf = startWorkflow(input, id, S.session, p?.version ?? 0, now)
    if ('error' in wf) return result(`Not started: ${wf.error}`)
    putWf(wf)
    await setActive($, id)
    await bossEvent($, 'workflow.started', wf, { goal: wf.goal, project: wf.project, done_when: wf.done_when, steps: wf.steps.map((s) => s.id), policy_version: wf.policy_version })
    return result(`Started ${id}. Steps: ${wf.steps.map((s) => `${s.id}${s.owner ? ` [${s.owner}]` : ''}`).join(', ')}.\nBrief header for step 1: "workflow: ${id}  step: ${wf.steps[0].id}  attempt: 1".\nCaps: $${p?.budgets.workflow_usd ?? '?'} per workflow, $${p?.budgets.worker_usd ?? '?'} per worker, ${p?.budgets.max_workers_per_workflow ?? '?'} agents.`)
  })

  on('tool.call', { tool: 'mcp__boss__step' }, async ($, e) => {
    const wf = await getWf($, S.active)
    if (!wf) return result('No active workflow. Start one with mcp__boss__workflow_start or resume one with mcp__boss__status.')
    const u = e as unknown as { step: string; status: StepStatus; artifacts?: string[]; verified_by?: string; reason?: string; next?: string }
    const prior = wf.steps.find((s) => s.id === u.step)?.artifacts ?? []
    const makers = u.status === 'done' ? await makersOf($, wf.id, [...prior, ...(u.artifacts ?? [])]) : []
    const out = updateStep(wf, u, S.policy?.checkers ?? [], new Date(), makers)
    if ('error' in out) {
      await emit($, 'policy.denied', { workflow: wf.id, step: u.step, role: 'boss', data: { rule: 'verification', target: 'step', reason: out.error.slice(0, 160) } })
      return result(`Refused: ${out.error}`)
    }
    putWf(out)
    await bossEvent($, 'workflow.step', out, { percent_done: percentDone(out), status: u.status, artifacts: u.artifacts, verified_by: u.verified_by, reason: u.reason }, u.step)
    if (u.status === 'failed') await remember($, { type: 'step.failed', workflow: wf.id, step: u.step, reason: u.reason })
    await refreshBand($)
    return result(`Step ${u.step}: ${u.status}.${out.next ? ` Next: ${out.next}` : ''}`)
  })

  on('tool.call', { tool: 'mcp__boss__add_step' }, async ($, e) => {
    const wf = await getWf($, S.active)
    if (!wf) return result('No active workflow.')
    const out = addStep(wf, e as unknown as { id?: string; title?: string; owner?: string }, new Date())
    if ('error' in out) return result(`Not added: ${out.error}`)
    putWf(out)
    return result(`Added. Steps: ${out.steps.map((s) => s.id).join(', ')}`)
  })

  on('tool.call', { tool: 'mcp__boss__workflow_complete' }, async ($) => {
    const wf = await getWf($, S.active)
    if (!wf) return result('No active workflow.')
    const out = completeWorkflow(wf, new Date())
    if ('error' in out) return result(`Refused: ${out.error}`)
    putWf(out)
    await bossEvent($, 'workflow.completed', out, { duration_ms: Date.now() - Date.parse(wf.created), usd_total: out.usd })
    await setActive($, undefined)
    return result(`Workflow ${wf.id} complete. Cost ${money(out.usd)}, ${workerCount(out)} agents. Show it with mcp__boss__kpi {card: "workflow", workflow: "${wf.id}"}.`)
  })

  on('tool.call', { tool: 'mcp__boss__workflow_fail' }, async ($, e) => {
    const wf = await getWf($, S.active)
    if (!wf) return result('No active workflow.')
    const reason = String((e as unknown as { reason?: string }).reason ?? 'no reason')
    putWf(failWorkflow(wf, reason, new Date()))
    await bossEvent($, 'workflow.failed', wf, { reason })
    await remember($, { type: 'workflow.failed', workflow: wf.id, reason })
    await setActive($, undefined)
    return result(`Workflow ${wf.id} failed: ${reason}. Recorded in memory/failures.jsonl.`)
  })

  on('tool.call', { tool: 'mcp__boss__cancel' }, async ($, e) => {
    const input = e as unknown as { workflow?: string; reason?: string }
    const wf = await getWf($, input.workflow ?? S.active)
    if (!wf) return result('No such workflow.')
    putWf(cancelWorkflow(wf, input.reason ?? 'cancelled by the user', new Date()))
    await bossEvent($, 'workflow.cancelled', wf, { reason: input.reason })
    if (wf.id === S.active) await setActive($, undefined)
    const running = [...S.agents.values()].filter((a) => a.workflow === wf.id && a.status === 'running').length
    return result(`Cancelled ${wf.id}. ${running} running agents are denied every further tool call and spawn, so they stop and report.`)
  })

  on('tool.call', { tool: 'mcp__boss__approval' }, async ($, e) => {
    const wf = await getWf($, S.active)
    if (!wf) return result('No active workflow.')
    const input = e as unknown as { question?: string; answer?: string }
    if (input.answer) {
      putWf(resolveApproval(wf, input.answer, new Date()))
      await bossEvent($, 'approval.resolved', wf, { answer: input.answer.slice(0, 200) })
      await refreshBand($)
      return result('Answer recorded; the workflow is active again.')
    }
    if (!input.question) return result('Give a question or an answer.')
    putWf(requestApproval(wf, input.question, new Date()))
    await bossEvent($, 'approval.requested', wf, { question: input.question.slice(0, 200) })
    await refreshBand($)
    return result('Recorded. Ask the user now, in one short message, and stop until they answer.')
  })

  on('tool.call', { tool: 'mcp__boss__status' }, async ($, e) => {
    const resume = (e as unknown as { resume?: string }).resume
    if (resume) {
      const found = await getWf($, resume)
      if (!found) return result(`No workflow ${resume}.`)
      const wf = openWindow(found, S.session)
      if (wf !== found) putWf(wf)
      await setActive($, wf.id)
      return result(resumeBlock(wf))
    }
    const wf = await getWf($, S.active)
    if (wf) return result(resumeBlock(wf))
    const all = await listWorkflows($)
    if (!all.length) return result('No workflows yet.')
    return result(all.slice(0, 10).map((w) => `- ${w.id} (${w.status}) ${money(w.usd)}: ${w.goal.slice(0, 70)}${w.next ? ` — next: ${w.next}` : ''}`).join('\n'))
  })

  on('tool.call', { tool: KPI_TOOL }, async ($, e) => {
    const input = e as unknown as { card?: string; workflow?: string }
    const k = computeKpis(await recentEvents($, S.boardDays))
    const card = cardFor(input.card ?? 'overview', k, await getWf($, input.workflow ?? S.active))
    await update($, cardsAtom, (all) => ({ ...Object.fromEntries(Object.entries(all).slice(-30)), [String(e.tool_use_id)]: card }))
    return result(cardText(card))
  })

  on('tool.call', { tool: 'mcp__boss__where' }, async ($, e) => {
    const home = String((await $.env.get('HOME')) ?? '')
    const reg = await loadRegistry($, ctxDir())
    if (!reg) return result('No registry. Run /boss:setup.')
    const project = (e as unknown as { project?: string }).project
    if (!project) return result(await contextFor($, ctxDir(), await $.session.cwd()))
    return result(await projectCard($, ctxDir(), reg, home, project))
  })

  on('tool.call', { tool: 'mcp__boss__projects' }, async ($) => {
    const reg = await loadRegistry($, ctxDir())
    return result(reg ? renderBoard(reg, String((await $.env.get('HOME')) ?? '')) : 'No registry. Run /boss:setup.')
  })

  on('tool.call', { tool: 'mcp__boss__run_status' }, async ($, e) => {
    return result((await runsText($, ctxDir(), (e as unknown as { project?: string }).project)) ?? 'No registry. Run /boss:setup.')
  })

  on('tool.call', { tool: 'mcp__boss__run_update' }, async ($, e) => {
    const input = e as unknown as { project: string; fields?: Record<string, unknown> }
    const path = `${ctxDir()}/.runtime/runs/${input.project}.json`
    try {
      const run = updateRun(parseRun(await readOr($, path)), String(input.project), input.fields ?? {}, new Date().toISOString())
      await $.fs.write(path, JSON.stringify(run, null, 2) + '\n')
      return result(`Run ${input.project}: stage ${run.stage ?? '?'}, status ${run.status}${run.next ? `, next: ${run.next}` : ''}`)
    } catch (err) {
      return result(`Not updated: ${err instanceof Error ? err.message : String(err)}`)
    }
  })

  on('tool.call', { tool: 'mcp__boss__ticket_update' }, async ($, e) => {
    const input = e as unknown as { project: string; ticket: string; fields?: Record<string, unknown> }
    const write = S.ticketWrites.then(async () => {
      const path = await ticketPath($, ctxDir(), input.project, input.ticket)
      if (!path) throw new Error(`ticket ${input.ticket} has no file under context/${input.project}/epic/`)
      const text = String(await $.fs.read(path))
      await $.fs.write(path, setTicketFields(text, input.fields ?? {}, new Date().toISOString().slice(0, 10)))
      if (['review', 'done', 'blocked'].includes(String(input.fields?.status))) {
        const p = ticketPaths(ctxDir(), input.project, String(input.ticket))
        if (await $.fs.exists(p.dir)) await $.fs.write(p.claim, JSON.stringify({ session: S.session, expires: 0 }) + '\n')
      }
    })
    S.ticketWrites = write.catch(() => {})
    try {
      await write
      return result(`Updated ${input.ticket}: ${JSON.stringify(input.fields)}`)
    } catch (err) {
      return result(`Not updated: ${err instanceof Error ? err.message : String(err)}`)
    }
  })

  // Execution guard: destructive commands, Claude attribution, and a push or PR from a ticket
  // branch without a GREEN verdict for its HEAD never run.
  on('tool.call', { tool: 'Bash' }, async ($, e, next) => {
    const command = String((e as unknown as { command?: string }).command ?? '')
    const reason = checkBash(command) ?? (await shipGate($, ctxDir(), command))
    // checkBash is pure and runs first, so a file-system fault can only affect the ship gate.
    if (reason) {
      const live = e.agentId ? S.agents.get(e.agentId) : undefined
      await emit($, 'policy.denied', { workflow: live?.workflow, agent: live?.id, agent_type: live?.type, role: live?.role ?? 'boss', data: { rule: reason.startsWith('Ship gate') ? 'ship-gate' : 'guard', target: 'Bash', reason: reason.slice(0, 160) } })
      return { deny: reason }
    }
    return next(e)
  }).catch(($, e, next) => (next.called ? next(e) : { deny: 'The command guard failed; the command did not run. Try again or ask Keshav.' }))

  // Keshav is the sole author: no attribution trailer or PR footer.
  on('attribution.text', async ($, e, next) => {
    if (e.kind === 'commit' || e.kind === 'pr') return { text: '' }
    return next(e)
  })

  // Lazy MCP: every MCP tool except this plugin's own stays behind tool search.
  on('tool.describe', async ($, e, next) => {
    const r = await next(e)
    if (e.tool.startsWith('mcp__') && !e.tool.startsWith('mcp__boss__')) return { ...r, isDeferred: true }
    return r
  })

  on('command.run', { command: 'sage-board' }, async ($) => {
    await refreshBoard($)
    await $.ui.open({ id: PANE, title: 'Sage board' })
    return { text: 'Sage board opened.' }
  })

  // ---- drawing ----------------------------------------------------------------------------------

  // The KPI card in the chat: a "Boss Plugin" header in place of the tool row (ctrl+o shows the row),
  // the card, the live strip, and the names of the other cards.
  on('ui.render', { component: 'ToolUse' }, async ($, e, next) => {
    if (e.props.tool !== KPI_TOOL || e.props.isRunning || e.props.isErrored) return next(e)
    const card = (await read($, cardsAtom))[e.props.tool_use_id]
    if (!card) return next(e)
    const live = await read($, liveAtom)
    const { Box, Text } = $.ui.resolve(e)
    const row = e.props.isExpanded ? await next(e) : null
    return (
      <Box flexDirection="column" borderStyle="round" borderColor="claude" paddingX={1} width="100%" gap={e.surface === 'terminal' ? 0 : 1}>
        <Text bold color="claude">◆ Boss Plugin</Text>
        {row}
        {drawBody($, e, card)}
        {live ? drawLive($, e, live) : null}
        <Text dimColor wrap="wrap">{OTHER_CARDS(card.kind)}</Text>
      </Box>
    )
  })

  // The board pane: every card, then the activity feed.
  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text } = $.ui.resolve(e)
    const board = await read($, boardAtom)
    if (!board) return <Text dimColor>No events yet. Start a workflow, then run /sage-board again.</Text>
    const cols = e.viewport?.columns ?? 80
    return (
      <Box flexDirection="column" gap={1}>
        <Text dimColor>last {board.days} days · updated {board.updated.slice(11, 19)}</Text>
        <Box flexDirection="row" flexWrap="wrap" gap={1}>
          {board.cards.map((c) => drawCard($, e, c, cols >= 100 ? '49%' : '100%'))}
        </Box>
        <Box flexDirection="column">
          <Text bold>Activity</Text>
          {board.feed.map((f) => <Text dimColor wrap="truncate-end">{f.ts.slice(11, 19)}  {f.text}</Text>)}
        </Box>
      </Box>
    )
  })

  // The band above the prompt while a workflow runs.
  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const band = await read($, bandAtom)
    if (!band || e.props.hasSurvey) return next(e)
    const { Box, Button, Svg, Text } = $.ui.resolve(e)
    const stepText = band.status === 'waiting_user' ? 'waiting on you' : band.step ?? band.status
    const plugin = band.plugin ? band.plugin[0].toUpperCase() + band.plugin.slice(1) : undefined
    const limit = (await read($, liveAtom))?.limits.find((l) => l.kind === 'five_hour')
    const pct = limit ? Math.round(limit.percent) : undefined
    const agents = `${band.agents}/${band.maxAgents} agents`
    const board = (
      <Button key="board" label="Board" onPress={async () => { await refreshBoard($); await $.ui.open({ id: PANE, title: 'Sage board' }) }}>
        <Text backgroundColor="claude" color="inverseText" size="caption" weight="semibold"> Board </Text>
      </Button>
    )
    if (e.surface === 'terminal') {
      return (
        <Box flexDirection="row" justifyContent="space-between" width="100%" gap={1}>
          <Box flexDirection="row" gap={1} flexShrink={1}>
            <Text color="claude">◆ Boss</Text>
            {plugin ? <Text bold>{plugin}</Text> : null}
            <Text italic wrap="truncate-end">{stepText}</Text>
          </Box>
          <Box flexDirection="row" gap={1}>
            <Text dimColor>{agents}</Text>
            {limit ? <Text color={levelTone(limit.percent / 100)}>session limit {pct}%</Text> : null}
            {board}
          </Box>
        </Box>
      )
    }
    // The desktop and the editor draw Text in their own face; SVG carries the claude.ai serif for every word.
    const svg = (key: string, text: string, o: SvgText) => {
      const g = textSvg(text, o)
      return <Svg key={key} source={g.source} width={g.width} height={g.height} alt={text} />
    }
    const limitColor = pct === undefined ? '' : pct >= 80 ? '#e5534b' : pct >= 50 ? '#d4a72c' : '#6cc787'
    return (
      // Two groups that wrap as wholes. The left one starts from zero width (min 35% of the row) and grows, so the
      // row stays on one line while it can: the step title shrinks first, cropped at its right end. When
      // even that is too narrow, the right group goes to its own line, still right-aligned.
      <Box flexDirection="row" flexWrap="wrap" alignItems="center" width="100%" columnGap="sm" rowGap="xs">
        <Box flexDirection="row" alignItems="center" columnGap="xs" flexGrow={1000} width={0} minWidth="35%" overflow="hidden">
          {svg('boss', '◆ Boss', { size: 12, color: '#D97757' })}
          {plugin ? svg('plugin', plugin, { size: 12, bold: true, color: '#e6e6e6' }) : null}
          <Box flexDirection="row" flexShrink={1} minWidth={0} overflow="hidden">
            {svg('step', stepText, { italic: true, size: 11, color: '#9a9a9a' })}
          </Box>
        </Box>
        <Box flexDirection="row" alignItems="center" columnGap="xs" flexGrow={1} justifyContent="flex-end">
          {svg('agents', agents, { size: 12, color: '#9a9a9a' })}
          {limit ? svg('limit', `session limit ${pct}%`, { size: 12, color: limitColor }) : null}
          {board}
        </Box>
      </Box>
    )
  })

  on('session.end', async ($, e, next) => {
    S.progress?.cancel()
    await flush($)
    return next(e)
  })
}
