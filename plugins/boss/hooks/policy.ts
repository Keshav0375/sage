// The factory policy: one file (context/policy.json) for every bound. Pure functions only.
// Decision order: plugins/factory/skills/software-factory/references/policy.md.

export type Effort = 'low' | 'medium' | 'high' | 'xhigh' | 'max'
export type Role = 'boss' | 'scope' | 'coordinator' | 'worker' | 'checker'
export type Price = { input: number; output: number; cache_write: number; cache_read: number }

export type RoleSpec = {
  model?: string
  /** Highest model a brief may ask for (`model:` line); defaults to `model`. */
  max_model?: string
  effort?: Effort
  max_concurrent: number
  timeout_min: number
  may_spawn: Role[]
  tools_deny: string[]
  write?: string[]
}

export type AgentSpec = Partial<Omit<RoleSpec, 'may_spawn'>> & { role: Role; spawns?: string[] }

export type Capability = { lead?: string; skills?: string[]; when?: string }

/** The bounds a plugin may have of its own: context/policy.json `profiles.<plugin>`, never a manifest. */
export type Profile = { worker_usd: number; worker_warn_usd?: number; max_depth: number; max_attempts: number; main_max_concurrent: number; escalate: boolean }

export type Policy = {
  version: number
  main: { model?: string; effort?: Effort; max_concurrent: number; may_spawn: Role[]; spawns: string[] }
  roles: Record<Exclude<Role, 'boss'>, RoleSpec>
  agents: Record<string, AgentSpec>
  default_role: Exclude<Role, 'boss'>
  checkers: string[]
  budgets: { workflow_usd: number; worker_usd: number; max_workers_per_workflow: number; max_depth: number }
  retry: { max_attempts: number; escalate: string[] }
  profiles?: Record<string, Profile>
  /** Header lines every brief must carry, so the parent decides them at run time. */
  brief_required: string[]
  prices: Record<string, Price>
  capabilities: Record<string, Capability>
  /** Plugins with no usable manifest, or not enabled, with the reason: none of their agents starts. */
  blocked?: Record<string, string>
}

/** An agent type resolved against its role defaults. */
export type Resolved = {
  type: string
  role: Role
  model?: string
  max_model?: string
  effort?: Effort
  max_concurrent: number
  timeout_min: number
  may_spawn: Role[]
  spawns: string[]
  tools_deny: string[]
  write?: string[]
}

export type Deny = { rule: string; reason: string }

const EFFORTS: Effort[] = ['low', 'medium', 'high', 'xhigh', 'max']
const ROLES: Role[] = ['boss', 'scope', 'coordinator', 'worker', 'checker']

const effortOf = (v: unknown): Effort | undefined => (EFFORTS.includes(v as Effort) ? (v as Effort) : undefined)
const num = (v: unknown, d: number): number => (typeof v === 'number' && Number.isFinite(v) && v >= 0 ? v : d)
const strs = (v: unknown): string[] => (Array.isArray(v) ? v.filter((x) => typeof x === 'string') : [])
const str = (v: unknown): string | undefined => (typeof v === 'string' && v ? v : undefined)
const roles = (v: unknown): Role[] => strs(v).filter((r) => ROLES.includes(r as Role)) as Role[]
const obj = (v: unknown): Record<string, unknown> => (v && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, unknown>) : {})
const entries = (v: unknown) => Object.entries(obj(v)).filter(([k]) => !k.startsWith('_'))

const ROLE_DEFAULTS: Record<Exclude<Role, 'boss'>, RoleSpec> = {
  scope: { model: 'opus', effort: 'medium', max_concurrent: 3, timeout_min: 120, may_spawn: ['coordinator', 'checker'], tools_deny: ['Edit', 'NotebookEdit', 'Bash'], write: ['memory/workflows/{workflow}/**'] },
  coordinator: { model: 'sonnet', effort: 'medium', max_concurrent: 3, timeout_min: 60, may_spawn: ['worker', 'checker'], tools_deny: ['Edit', 'NotebookEdit', 'Bash'], write: ['memory/workflows/{workflow}/**'] },
  worker: { model: 'sonnet', effort: 'low', max_concurrent: 0, timeout_min: 15, may_spawn: [], tools_deny: [], write: ['context/*/**', 'memory/workflows/{workflow}/**'] },
  checker: { model: 'sonnet', effort: 'medium', max_concurrent: 0, timeout_min: 15, may_spawn: [], tools_deny: ['Edit', 'NotebookEdit'], write: ['memory/workflows/{workflow}/**'] },
}

function roleSpec(raw: unknown, d: RoleSpec): RoleSpec {
  const r = obj(raw)
  const spec: RoleSpec = {
    max_concurrent: num(r.max_concurrent, d.max_concurrent),
    timeout_min: num(r.timeout_min, d.timeout_min),
    may_spawn: 'may_spawn' in r ? roles(r.may_spawn) : d.may_spawn,
    tools_deny: 'tools_deny' in r ? strs(r.tools_deny) : d.tools_deny,
  }
  const model = str(r.model) ?? d.model
  if (model) spec.model = model
  const maxModel = str(r.max_model) ?? d.max_model
  if (maxModel) spec.max_model = maxModel
  const effort = effortOf(r.effort) ?? d.effort
  if (effort) spec.effort = effort
  const write = 'write' in r ? strs(r.write) : d.write
  if (write) spec.write = write
  return spec
}

export function parsePolicy(text: string): Policy {
  const d = obj(JSON.parse(text))
  const main = obj(d.main)
  const agents: Record<string, AgentSpec> = {}
  for (const [k, v] of entries(d.agents)) {
    const a = obj(v)
    const role = ROLES.includes(a.role as Role) ? (a.role as Role) : undefined
    if (!role || role === 'boss') continue
    const spec: AgentSpec = { role }
    if (str(a.model)) spec.model = str(a.model)
    if (str(a.max_model)) spec.max_model = str(a.max_model)
    if (effortOf(a.effort)) spec.effort = effortOf(a.effort)
    if ('max_concurrent' in a) spec.max_concurrent = num(a.max_concurrent, 0)
    if ('timeout_min' in a) spec.timeout_min = num(a.timeout_min, 15)
    if ('tools_deny' in a) spec.tools_deny = strs(a.tools_deny)
    if ('write' in a) spec.write = strs(a.write)
    if ('spawns' in a) spec.spawns = strs(a.spawns)
    agents[k] = spec
  }
  const prices: Record<string, Price> = {}
  for (const [k, v] of entries(d.prices)) {
    const p = obj(v)
    prices[k] = { input: num(p.input, 0), output: num(p.output, 0), cache_write: num(p.cache_write, 0), cache_read: num(p.cache_read, 0) }
  }
  const capabilities: Record<string, Capability> = {}
  for (const [k, v] of entries(d.capabilities)) {
    const c = obj(v)
    capabilities[k] = { lead: str(c.lead), skills: strs(c.skills), when: str(c.when) }
  }
  const r = obj(d.roles)
  const b = obj(d.budgets)
  const rt = obj(d.retry)
  const dr = str(d.default_role)
  const profiles: Record<string, Profile> = {}
  for (const [k, v] of entries(d.profiles)) {
    const x = obj(v)
    // a field left out keeps the central value
    profiles[k] = {
      worker_usd: num(x.worker_usd, num(b.worker_usd, 3)),
      worker_warn_usd: num(x.worker_warn_usd, 0),
      max_depth: num(x.max_depth, num(b.max_depth, 5)),
      max_attempts: Math.max(1, num(x.max_attempts, num(rt.max_attempts, 2))),
      main_max_concurrent: num(x.main_max_concurrent, num(main.max_concurrent, 3)),
      escalate: x.escalate !== false,
    }
  }
  return {
    profiles,
    version: num(d.version, 1),
    main: {
      model: str(main.model) ?? 'opus',
      effort: effortOf(main.effort) ?? 'medium',
      max_concurrent: num(main.max_concurrent, 3),
      may_spawn: 'may_spawn' in main ? roles(main.may_spawn) : ['scope'],
      spawns: strs(main.spawns),
    },
    roles: {
      scope: roleSpec(r.scope, ROLE_DEFAULTS.scope),
      coordinator: roleSpec(r.coordinator, ROLE_DEFAULTS.coordinator),
      worker: roleSpec(r.worker, ROLE_DEFAULTS.worker),
      checker: roleSpec(r.checker, ROLE_DEFAULTS.checker),
    },
    agents,
    default_role: dr === 'scope' || dr === 'coordinator' || dr === 'checker' ? dr : 'worker',
    checkers: strs(d.checkers),
    budgets: {
      workflow_usd: num(b.workflow_usd, 25),
      worker_usd: num(b.worker_usd, 3),
      max_workers_per_workflow: num(b.max_workers_per_workflow, 60),
      max_depth: num(b.max_depth, 5),
    },
    retry: { max_attempts: Math.max(1, num(rt.max_attempts, 2)), escalate: strs(rt.escalate).length ? strs(rt.escalate) : ['haiku', 'sonnet', 'opus'] },
    brief_required: strs(d.brief_required),
    prices,
    capabilities,
  }
}

const pluginOf = (type: string): string => (type.includes(':') ? type.split(':')[0] ?? '' : '')

/** The bounds of one agent type: its plugin's profile, else the central ones. */
export function limitsOf(p: Policy, type: string): Profile {
  const plugin = pluginOf(type)
  if (p.profiles && Object.hasOwn(p.profiles, plugin)) return p.profiles[plugin] as Profile
  return { worker_usd: p.budgets.worker_usd, max_depth: p.budgets.max_depth, max_attempts: p.retry.max_attempts, main_max_concurrent: p.main.max_concurrent, escalate: true }
}

/** Why no agent of this plugin may start; undefined when it may. */
export function blockedReason(p: Policy, type: string): string | undefined {
  const plugin = pluginOf(type)
  return p.blocked && Object.hasOwn(p.blocked, plugin) ? p.blocked[plugin] : undefined
}

/** The policy of one agent type; an unknown type gets the default role. */
export function resolveAgent(p: Policy, type: string): Resolved {
  const a = p.agents[type]
  const role = (a?.role ?? p.default_role) as Exclude<Role, 'boss'>
  const base = p.roles[role]
  const out: Resolved = {
    type,
    role,
    max_concurrent: a?.max_concurrent ?? (a?.spawns?.length ? Math.max(1, base.max_concurrent) : base.max_concurrent),
    timeout_min: a?.timeout_min ?? base.timeout_min,
    may_spawn: base.may_spawn,
    spawns: a?.spawns ?? [],
    tools_deny: a?.tools_deny ?? base.tools_deny,
  }
  const model = a?.model ?? base.model
  if (model) out.model = model
  const maxModel = a?.max_model ?? base.max_model
  if (maxModel) out.max_model = maxModel
  const effort = a?.effort ?? base.effort
  if (effort) out.effort = effort
  const write = a?.write ?? base.write
  if (write) out.write = write
  // an agent that already runs: take what can be taken. New ones are refused in decideSpawn.
  if (blockedReason(p, type)) {
    // Bash too: it is a way to write and to start agents.
    return { ...out, may_spawn: [], spawns: [], write: [], tools_deny: [...new Set([...out.tools_deny, 'Bash'])] }
  }
  return out
}

// ---- plugin manifests (plugins/<name>/factory.json) ----------------------------------------------
// Format and limits: plugins/factory/skills/software-factory/references/manifest.md.

export type Manifest = { leads: string[]; capabilities: Record<string, unknown>; agents: Record<string, unknown> }

/** One plugin of the marketplace; `text` is undefined when it has no readable manifest. */
export type PluginSource = { name: string; enabled: boolean; text?: string; broken?: string }

const AGENT_FIELDS = ['role', 'model', 'max_model', 'effort', 'timeout_min', 'max_concurrent', 'spawns', 'write', 'tools_deny']

const isStrs = (v: unknown) => Array.isArray(v) && v.every((x) => typeof x === 'string')
const isObj = (v: unknown) => Boolean(v) && typeof v === 'object' && !Array.isArray(v)

/** Why a manifest may not write this glob; undefined when it may. An allow list; lower case, as macOS ignores case. */
function badWrite(glob: string): string | undefined {
  // ASCII only: macOS also folds some other letters onto these ("ſ" is "s")
  if (/[^\x20-\x7e]/.test(glob)) return 'has a character outside ASCII'
  const parts = glob.toLowerCase().split('/')
  if (parts.some((s) => s === '' || s === '.' || s === '..')) return 'has an empty, . or .. part'
  if (parts.some((s) => s.includes('**') && s !== '**')) return 'has ** that is not a whole part'
  // each wildcard multiplies the matching time of one tool call, `**` the most
  if (parts.filter((s) => s === '**').length > 2) return 'has more than 2 **'
  if ((glob.match(/\*\*|\*|\?/g) ?? []).length > 4) return 'has more than 4 wildcards'
  const [top, sub = '', third] = parts
  if ((top === 'context' || top === '.epic') && parts.length >= 3 && sub !== '**') return undefined
  if (top === 'memory' && parts.length >= 2 && !/[*?]/.test(sub)) {
    if (sub === 'workflows' ? third === '{workflow}' && parts.length >= 4 : !['events', 'kpi', 'failures.jsonl'].includes(sub)) return undefined
  }
  return 'is not allowed: use context/<folder>/..., .epic/<folder>/... or memory/<folder>/... (not events, kpi, failures.jsonl; workflows only as memory/workflows/{workflow}/...)'
}

/** A manifest held to the limits of context/policy.json: the parsed manifest, or the first refusal. */
export function checkManifest(name: string, text: string, central: string): { manifest: Manifest } | { error: string } {
  const no = (field: string, why: string) => ({ error: `plugin ${name}: ${field} ${why}` })
  let d: Record<string, unknown>
  try {
    const raw = JSON.parse(text)
    if (!isObj(raw)) return no('factory.json', 'is not an object')
    d = raw
  } catch (err) {
    return no('factory.json', `does not parse: ${err instanceof Error ? err.message : String(err)}`)
  }
  const c = obj(JSON.parse(central))
  const p = parsePolicy(central)
  const own = (id: string) => id.startsWith(`${name}:`) && id.length > name.length + 1
  for (const k of Object.keys(d)) {
    if (!k.startsWith('_') && !['leads', 'capabilities', 'agents'].includes(k)) return no(k, 'may be set only in context/policy.json')
  }
  if ('agents' in d && !isObj(d.agents)) return no('agents', 'is not an object')
  if ('capabilities' in d && !isObj(d.capabilities)) return no('capabilities', 'is not an object')
  if ('leads' in d && !isStrs(d.leads)) return no('leads', 'is not a list of strings')

  for (const [id, v] of entries(d.agents)) {
    const at = `agents.${id}`
    if (!own(id)) return no(at, `is outside the ${name}: prefix`)
    if (!isObj(v)) return no(at, 'is not an object')
    const a = obj(v)
    const override = obj(obj(c.agents)[id])
    const extra = Object.keys(a).find((k) => !k.startsWith('_') && !AGENT_FIELDS.includes(k))
    if (extra) return no(`${at}.${extra}`, 'is not a manifest field')
    if (a.role !== 'coordinator' && a.role !== 'worker' && a.role !== 'checker') return no(`${at}.role`, 'must be coordinator, worker or checker')
    const role = (str(override.role) ?? a.role) as Exclude<Role, 'boss'>
    const base = p.roles[role] ?? p.roles.worker
    const ceiling = str(override.max_model) ?? base.max_model ?? base.model
    for (const k of ['model', 'max_model']) {
      if (k in a && !(rank(str(a[k])) >= 0 && rank(str(a[k])) <= rank(ceiling))) return no(`${at}.${k}`, `is above the ${role} ceiling ${ceiling}`)
    }
    if ('effort' in a && !(effortOf(a.effort) && EFFORTS.indexOf(a.effort as Effort) <= EFFORTS.indexOf('high'))) return no(`${at}.effort`, 'must be low, medium or high')
    for (const k of ['timeout_min', 'max_concurrent'] as const) {
      const n = a[k]
      // 0 is not a small value here: timeout_min 0 sets no deadline
      if (k in a && !(typeof n === 'number' && Number.isInteger(n) && n >= 1 && n <= p.roles.scope[k])) return no(`${at}.${k}`, `must be a whole number from 1 to ${p.roles.scope[k]}, the scope value`)
    }
    for (const k of ['spawns', 'write', 'tools_deny']) if (k in a && !isStrs(a[k])) return no(`${at}.${k}`, 'is not a list of strings')
    const child = strs(a.spawns).find((s) => !own(s))
    if (child) return no(`${at}.spawns`, `names ${child}, outside the ${name}: prefix`)
    for (const w of strs(a.write)) {
      const why = badWrite(w)
      if (why) return no(`${at}.write`, `${w} ${why}`)
    }
    const dropped = 'tools_deny' in a ? base.tools_deny.filter((t) => !strs(a.tools_deny).includes(t)) : []
    if (dropped.length) return no(`${at}.tools_deny`, `removes ${dropped.join(', ')} of the ${role} role`)
  }

  // only the known, checked fields leave this function: nothing else of the file reaches the merge
  const agents = Object.fromEntries(entries(d.agents).map(([id, v]) => [id, Object.fromEntries(Object.entries(obj(v)).filter(([k]) => AGENT_FIELDS.includes(k)))]))
  const capabilities: Manifest['capabilities'] = {}
  const lead = strs(d.leads).find((l) => !own(l) || !(l in agents))
  if (lead) return no('leads', `names ${lead}: a lead is an agent of this manifest, with the ${name}: prefix`)
  const granted = strs(obj(c.plugin_grants)[name])
  for (const [cap, v] of entries(d.capabilities)) {
    const x = obj(v)
    if ('lead' in x && !(typeof x.lead === 'string' && (own(x.lead) || granted.includes(x.lead)))) return no(`capabilities.${cap}.lead`, `${typeof x.lead === 'string' ? x.lead : '(not a string)'} is outside the ${name}: prefix and not in plugin_grants.${name} of context/policy.json`)
    capabilities[cap] = { lead: str(x.lead), skills: strs(x.skills), when: str(x.when) }
  }
  return { manifest: { leads: strs(d.leads), capabilities, agents } }
}

/**
 * context/policy.json plus the plugin manifests. Order: central agent entry > manifest > role default.
 * A bad manifest is replaced by the plugin's last good text; with none, the plugin is blocked.
 */
export function mergePolicy(central: string, plugins: PluginSource[], lastGood: Map<string, string> = new Map()): { policy: Policy; problems: Record<string, string>; used: Record<string, Manifest> } {
  const c = obj(JSON.parse(central))
  const agents: Record<string, unknown> = {}
  const problems: Record<string, string> = {}
  const used: Record<string, Manifest> = {}
  const leads: string[] = []
  const blocked: Record<string, string> = {}
  const problem = (name: string, text: string) => (problems[name] = problems[name] ? `${problems[name]}; ${text}` : text)
  for (const s of plugins) {
    try {
      const known = lastGood.get(s.name)
      // no manifest and never had one: the agents keep the default role
      if (s.text === undefined && !s.broken && known === undefined) continue
      let got = s.text === undefined ? { error: `plugin ${s.name}: factory.json ${s.broken ?? 'is gone'}` } : checkManifest(s.name, s.text, central)
      if ('error' in got) {
        problem(s.name, got.error)
        const old = known === undefined ? undefined : checkManifest(s.name, known, central)
        if (!old || 'error' in old) {
          blocked[s.name] = got.error
          continue
        }
        got = old
      } else lastGood.set(s.name, s.text as string)
      // the agents of a plugin that is not enabled get no rights
      if (!s.enabled) {
        blocked[s.name] = `plugin ${s.name} is not enabled in .claude/settings.json`
        continue
      }
      used[s.name] = got.manifest
      Object.assign(agents, got.manifest.agents)
      leads.push(...got.manifest.leads)
    } catch (err) {
      // whatever a manifest holds, the central policy stays in force
      blocked[s.name] = `plugin ${s.name}: factory.json cannot be used: ${err instanceof Error ? err.message : 'unknown error'}`
      problem(s.name, blocked[s.name] as string)
    }
  }
  // a capability name: central wins, then boss; two other plugins with one name get neither
  const centralCaps = Object.fromEntries(entries(c.capabilities))
  const owners = new Map<string, string[]>()
  for (const [name, m] of Object.entries(used)) for (const k of Object.keys(m.capabilities)) owners.set(k, [...(owners.get(k) ?? []), name])
  const capabilities: [string, unknown][] = []
  for (const [k, names] of owners) {
    if (Object.hasOwn(centralCaps, k)) continue
    const owner = names.includes('boss') ? 'boss' : names.length === 1 ? names[0] : undefined
    if (owner) capabilities.push([k, used[owner]?.capabilities[k]])
    else for (const name of names) {
      problem(name, `plugin ${name}: capabilities.${k} is declared by ${names.join(' and ')}: refused for all of them`)
      delete used[name]?.capabilities[k]
    }
  }
  for (const [k, v] of entries(c.agents)) agents[k] = { ...obj(agents[k]), ...obj(v) }
  const main = obj(c.main)
  const policy = parsePolicy(JSON.stringify({
    ...c,
    main: { ...main, spawns: [...new Set([...strs(main.spawns), ...leads])] },
    agents,
    capabilities: { ...Object.fromEntries(capabilities), ...centralCaps },
  }))
  // a manifest's own strings end up in these texts, and the texts in the boss context
  const cut = (o: Record<string, string>) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, v.slice(0, 300)]))
  if (Object.keys(blocked).length) policy.blocked = cut(blocked)
  return { policy, problems: cut(problems), used }
}

/** The main loop (the boss) as a parent. */
export function bossAsParent(p: Policy): Resolved {
  return { type: 'boss', role: 'boss', model: p.main.model, effort: p.main.effort, max_concurrent: p.main.max_concurrent, timeout_min: 0, may_spawn: p.main.may_spawn, spawns: p.main.spawns, tools_deny: [] }
}

/** One step up the escalation ladder; the same model at the top or when unknown. */
const MODEL_RANK = ['haiku', 'sonnet', 'opus']
/** Rank of a model alias or id; -1 when unknown (an unknown ask is ignored). */
const rank = (m: string | undefined): number => (m ? MODEL_RANK.findIndex((x) => m.includes(x)) : -1)

export function escalate(p: Policy, model: string | undefined): string | undefined {
  if (!model) return model
  const i = p.retry.escalate.findIndex((m) => model.includes(m))
  return i >= 0 && i < p.retry.escalate.length - 1 ? p.retry.escalate[i + 1] : model
}

export type SpawnInput = {
  child: string
  parent: Resolved
  parentDepth: number
  runningChildren: number
  attempt: number
  workflow?: { status: string; workers: number; usd: number }
  /** Model and effort the brief asks for, from the task (`model:` / `effort:` header lines). */
  want?: { model?: string; effort?: Effort }
  /** Required brief lines that are missing or invalid (`briefGaps`). */
  gaps?: string[]
  /** Other faults the brief lint refuses (`briefLint`), each with how to fix it. */
  faults?: string[]
}

export type SpawnDecision = { deny: Deny } | { model?: string; effort?: Effort; deadlineMin: number; role: Role; escalated: boolean; depth: number; route: { model: Route; effort: Route } }

/** Where a spawn's model or effort came from: the brief asked and got it, asked above the ceiling, or asked nothing. */
export type Route = 'asked' | 'clamped' | 'default'

export function decideSpawn(p: Policy, s: SpawnInput): SpawnDecision {
  const c = resolveAgent(p, s.child)
  const why = blockedReason(p, s.child)
  if (why) return { deny: { rule: 'plugin-blocked', reason: `${s.child} is not started: ${why}. Do the step without this plugin, or tell the user to fix it.` } }
  if (s.workflow && s.workflow.status === 'cancelled') return { deny: { rule: 'cancelled', reason: 'The workflow is cancelled. Stop and report what you have.' } }
  const allowed = s.parent.spawns.includes(s.child) || s.parent.may_spawn.includes(c.role)
  if (!allowed) {
    const can = [...s.parent.may_spawn.map((r) => `any ${r}`), ...s.parent.spawns].join(', ') || 'nothing'
    return { deny: { rule: 'spawn-rule', reason: `${s.parent.type} (${s.parent.role}) may not spawn ${s.child} (${c.role}). It may spawn: ${can}. Do the step through the right coordinator, or return to your parent.` } }
  }
  const faults = s.faults ?? []
  if (s.gaps?.length) faults.unshift(`The brief for ${s.child} has no valid ${s.gaps.map((g) => `"${g}:"`).join(', ')} line. The parent decides these for each task. Add them and spawn again.`)
  if (faults.length) return { deny: { rule: 'brief', reason: faults.join(' ') } }
  const depth = s.parentDepth + 1
  const lim = limitsOf(p, s.child)
  if (depth > lim.max_depth) return { deny: { rule: 'depth', reason: `Spawn depth ${depth} passes the limit ${lim.max_depth}. Return to your parent.` } }
  // the main chat's limit follows the child's plugin; every other parent keeps its own
  const atOnce = Math.max(1, s.parent.role === 'boss' ? lim.main_max_concurrent : s.parent.max_concurrent)
  if (s.runningChildren >= atOnce) {
    return { deny: { rule: 'concurrency', reason: `${s.parent.type} already runs ${s.runningChildren} agents (limit ${atOnce}). Wait for one to report, then spawn the next.` } }
  }
  if (s.workflow) {
    if (s.workflow.workers >= p.budgets.max_workers_per_workflow) return { deny: { rule: 'worker-cap', reason: `The workflow started ${s.workflow.workers} agents in this chat (limit ${p.budgets.max_workers_per_workflow}). Start no more agents here: save the state, then continue in a new chat, where the budget is full again.` } }
    if (s.workflow.usd >= p.budgets.workflow_usd) return { deny: { rule: 'budget', reason: `The workflow cost $${s.workflow.usd.toFixed(2)} in this chat (cap $${p.budgets.workflow_usd}). Start no more agents here: save the state, then continue in a new chat, where the budget is full again.` } }
  }
  if (s.attempt > lim.max_attempts) return { deny: { rule: 'retry-limit', reason: `Attempt ${s.attempt} of ${s.child} passes the retry limit ${lim.max_attempts}. Mark the step failed with the reason, or ask the user.` } }
  const escalated = s.attempt > 1
  const ceiling = c.max_model ?? c.model
  const asked = s.want?.model && rank(s.want.model) >= 0 && rank(s.want.model) <= rank(ceiling) ? s.want.model : c.model
  // the retry ladder (policy retry.escalate) caps how far a retry climbs
  const model = escalated && lim.escalate ? escalate(p, asked) : asked
  // a brief may set any effort up to high; higher needs the policy default
  const effort = s.want?.effort && EFFORTS.indexOf(s.want.effort) <= Math.max(EFFORTS.indexOf('high'), EFFORTS.indexOf(c.effort ?? 'low')) ? s.want.effort : c.effort
  const routeOf = (want: string | undefined, got: string | undefined): Route => (!want ? 'default' : want === got ? 'asked' : 'clamped')
  const out: SpawnDecision = { deadlineMin: c.timeout_min, role: c.role, escalated, depth, route: { model: routeOf(s.want?.model, asked), effort: routeOf(s.want?.effort, effort) } }
  if (model) out.model = model
  if (effort) out.effort = effort
  return out
}

/** `*` matches inside one path part, `**` any depth; `{workflow}` is the active workflow id. */
export function globMatch(glob: string, path: string, workflow = ''): boolean {
  const g = glob.replace('{workflow}', workflow || '\u0000')
  let re = ''
  for (let i = 0; i < g.length; i++) {
    const ch = g[i]
    if (ch === '*' && g[i + 1] === '*') {
      re += '.*'
      i++
      if (g[i + 1] === '/') i++
    } else if (ch === '*') re += '[^/]*'
    else if (ch === '?') re += '[^/]'
    else re += ch.replace(/[.+^${}()|[\]\\]/g, '\\$&')
  }
  return new RegExp(`^${re}$`).test(path)
}

/** The path relative to the harness root, or the absolute path when outside it. */
export function relPath(path: string, root: string): string {
  const r = root.replace(/\/$/, '') + '/'
  return path.startsWith(r) ? path.slice(r.length) : path
}

export const WRITE_TOOLS = ['Write', 'Edit', 'NotebookEdit']

/** True when an agent's write rule does not allow the path; an agent with no rule may write anywhere. */
export function outsideWrite(write: string[] | undefined, path: string, root: string, workflow?: string): boolean {
  if (!write) return false
  // `a/./b` and `a//b` are `a/b` on disk: match the file that is written, not the spelling
  const rel = relPath(path, root).replace(/\/(?:\.?\/)+/g, '/').replace(/(?:\/\.?)+$/, '')
  return rel.split('/').includes('..') || !write.some((g) => globMatch(g, rel, workflow))
}

export type ToolInput = {
  agent: Resolved
  tool: string
  path?: string
  root: string
  workflow?: string
  cancelled: boolean
  now: number
  deadline?: number
}

export function decideTool(t: ToolInput): { deny?: Deny; timedOut?: boolean } {
  if (t.cancelled) return { deny: { rule: 'cancelled', reason: 'The workflow is cancelled. Stop now and reply with what you have.' } }
  if (t.deadline && t.now > t.deadline) {
    return { timedOut: true, deny: { rule: 'timeout', reason: `Your time limit (${t.agent.timeout_min} min) has passed. Stop calling tools. Reply now: FAILED timeout, or DONE with what you finished.` } }
  }
  if (t.agent.tools_deny.includes(t.tool)) {
    return { deny: { rule: 'tool', reason: `${t.agent.type} (${t.agent.role}) may not use ${t.tool}. ${t.agent.role === 'scope' ? 'Scopes reason and delegate: give this work to a coordinator.' : t.agent.role === 'coordinator' ? 'Coordinators reason and delegate: give this work to a worker.' : 'Return the content to your parent instead.'}` } }
  }
  if (WRITE_TOOLS.includes(t.tool) && t.path && t.agent.write && outsideWrite(t.agent.write, t.path, t.root, t.workflow)) {
    return { deny: { rule: 'write-path', reason: `${t.agent.type} may write only: ${t.agent.write.join(', ').replace(/\{workflow\}/g, t.workflow || '<workflow>')}. ${relPath(t.path, t.root)} is outside. Return the content instead.` } }
  }
  return {}
}

/** The machine-read header of a brief: `workflow:`, `step:`, `attempt:` lines at the top. */
export function parseBrief(prompt: string): { workflow?: string; step?: string; attempt?: number; model?: string; effort?: Effort } {
  const out: { workflow?: string; step?: string; attempt?: number; model?: string; effort?: Effort } = {}
  for (const line of String(prompt).split('\n').slice(0, 8)) {
    for (const part of line.split(/\s{2,}|\t/)) {
      const m = part.trim().match(/^(workflow|step|attempt|model|effort):\s*(\S+)/)
      if (!m) continue
      if (m[1] === 'attempt') out.attempt = Math.max(1, parseInt(m[2], 10) || 1)
      else if (m[1] === 'model') { if (rank(m[2]) >= 0) out.model = m[2] }
      else if (m[1] === 'effort') { const e = effortOf(m[2]); if (e) out.effort = e }
      else out[m[1] as 'workflow' | 'step'] = m[2]
    }
  }
  return out
}

/** The required lines a brief lacks. Model and effort must be valid; the others need text on the line or below it. */
export function briefGaps(required: string[], prompt: string, want: { model?: string; effort?: Effort }): string[] {
  return required.filter((key) => {
    if (key === 'model') return rank(want.model) < 0
    if (key === 'effort') return !want.effort
    const lines = prompt.split('\n')
    const i = lines.findIndex((l) => l.startsWith(`${key}:`))
    if (i < 0) return true
    return !lines[i].slice(key.length + 1).trim() && !/^\s*[-*\d]/.test(lines[i + 1] ?? '')
  })
}
