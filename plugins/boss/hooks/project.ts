// Project context and the builder ledger (formerly the boss mod): the registry and project card,
// the plan from ticket files, the builder ledger checks on each builder spawn, the ship gate, and
// research run state. Every function takes $ and the context folder (<sage>/context).
import { parseRegistry, resolveCwd, renderCard, renderBoard, expandHome } from './registry.ts'
import { checkBash } from './guard.ts'
import {
  parseHeader, isTicketKey, parseReport, staleChecks, ticketPaths, ticketOfPath, shipTarget, shipBlock,
  parseClaim, claimedByOther, fixAttempts, deriveStep, renderRuns, CHECKS, CLAIM_MS,
} from './ledger.ts'
import { planOf, activeTickets, setTicketFields, ticketFileFor } from './tickets.ts'
import { parseRun, updateRun, runBlock, shouldCompact } from './runs.ts'

// Reads context/registry.json. Returns undefined when the file is missing.
export async function loadRegistry($, contextDir) {
  if (!contextDir) return undefined
  const path = `${contextDir}/registry.json`
  if (!(await $.fs.exists(path))) return undefined
  return parseRegistry(await $.fs.read(path))
}

// The project card for one project, with repo existence and state.md highlights.
export async function projectCard($, contextDir, reg, home, name, match) {
  const exists = {}
  for (const [repo, raw] of Object.entries(reg.projects[name]?.repos ?? {})) {
    exists[repo] = await $.fs.exists(expandHome(raw, home))
  }
  const state = await readOr($, `${contextDir}/${name}/state.md`)
  const plan = await loadPlan($, contextDir, name)
  return renderCard(reg, name, home, exists, state, match, plan.epics.length ? JSON.stringify(plan) : undefined)
}

// The project's epics and tickets, read from context/<p>/epic/ (see the boss:layout skill).
export async function loadPlan($, contextDir, project) {
  const root = `${contextDir}/${project}/epic`
  const files = { readme: await readOr($, `${root}/README.md`), epics: [] }
  if (!(await $.fs.exists(root))) return planOf(files)
  for (const d of await $.fs.list(root)) {
    if (d.kind !== 'dir') continue
    const tdir = `${root}/${d.name}/tickets`
    const tickets = []
    if (await $.fs.exists(tdir)) {
      for (const f of await $.fs.list(tdir)) if (f.kind === 'file' && f.name.endsWith('.md')) tickets.push(await $.fs.read(`${tdir}/${f.name}`))
    }
    files.epics.push({ epic: await readOr($, `${root}/${d.name}/epic.md`), tickets })
  }
  return planOf(files)
}

// The path of one ticket file by key, or undefined.
export async function ticketPath($, contextDir, project, key) {
  const epicKey = String(key).split('-T')[0]
  const root = `${contextDir}/${project}/epic`
  if (!(await $.fs.exists(root))) return undefined
  for (const d of await $.fs.list(root)) {
    if (d.kind !== 'dir' || !(d.name === epicKey || d.name.startsWith(`${epicKey}-`))) continue
    const tdir = `${root}/${d.name}/tickets`
    if (!(await $.fs.exists(tdir))) continue
    const name = ticketFileFor((await $.fs.list(tdir)).map((f) => f.name), String(key))
    if (name) return `${tdir}/${name}`
  }
  return undefined
}

// The context text for the session's working directory.
export async function contextFor($, contextDir, cwd) {
  if (!contextDir) return 'boss: no context folder. Run /boss:setup.'
  const home = (await $.env.get('HOME')) ?? ''
  const reg = await loadRegistry($, contextDir)
  if (!reg) return `boss: no registry at ${contextDir}/registry.json. Run /boss:setup.`
  const match = resolveCwd(reg, cwd, home)
  if (match) return await projectCard($, contextDir, reg, home, match.project, match)
  const sageRoot = contextDir.replace(/\/context\/?$/, '')
  if (cwd === sageRoot || cwd.startsWith(sageRoot + '/')) {
    return `You are in the harness repo (context at ${contextDir}). Architecture planning happens here.\n${renderBoard(reg, home)}`
  }
  return `Directory ${cwd} is not in the registry. Run /boss:register to add it to a project.`
}

export async function readOr($, path) {
  return (await $.fs.exists(path)) ? await $.fs.read(path) : undefined
}

export async function headOf($, worktree) {
  if (!(await $.fs.exists(worktree))) return undefined
  const r = await $.process.run(['git', '-C', worktree, 'rev-parse', 'HEAD'])
  return r.exitCode === 0 ? r.stdout.trim() : undefined
}

// The ledger rows for every in-progress or blocked ticket, from the ticket files and the files on disk.
export async function collectRuns($, contextDir, reg, only) {
  const rows = []
  for (const project of Object.keys(reg.projects)) {
    if (only && project !== only) continue
    const plan = await loadPlan($, contextDir, project)
    for (const t of activeTickets(plan)) {
      const p = ticketPaths(contextDir, project, t.ticket)
      const reports = {}
      for (const name of CHECKS) reports[name] = await readOr($, p.report(name))
      const head = await headOf($, p.worktree)
      const step = deriveStep({
        status: t.status, pr: t.pr, hasContext: await $.fs.exists(p.context),
        hasWorktree: await $.fs.exists(p.worktree), head, reports, verdict: await readOr($, p.verdict),
      })
      rows.push({ project, ticket: t.ticket, title: t.title, step, attempts: fixAttempts(await readOr($, p.log)), claim: parseClaim(await readOr($, p.claim)) })
    }
  }
  return rows
}

export async function runsText($, contextDir, only) {
  const reg = contextDir ? await loadRegistry($, contextDir) : undefined
  if (!reg) return undefined
  return renderRuns(await collectRuns($, contextDir, reg, only), await $.session.id(), Date.now())
}

// Ledger checks for a builder agent spawn. Returns { deny } or {}.
export async function ledgerSpawn($, contextDir, e) {
  const h = parseHeader(String(e.prompt ?? ''))
  if (!h.project || !isTicketKey(h.ticket)) {
    return { deny: 'Builder agents work on one ticket. Start the prompt with the lines "project: <p>" and "ticket: <E1-T1>" (and "worktree: <path>" after branching).' }
  }
  const p = ticketPaths(contextDir, h.project, h.ticket)
  const session = await $.session.id()
  const now = Date.now()
  const claim = parseClaim(await readOr($, p.claim))
  if (claimedByOther(claim, session, now)) {
    return { deny: `Ticket ${h.ticket} is claimed by another session until ${new Date(claim.expires).toISOString()}. Pick another ticket.` }
  }
  if (e.subagentType === 'builder:verifier') {
    const head = await headOf($, h.worktree ?? p.worktree)
    if (!head) return { deny: `No worktree with commits for ${h.ticket}. Branch and edit first.` }
    const reports = {}
    for (const name of CHECKS) reports[name] = await readOr($, p.report(name))
    const stale = staleChecks(reports, head)
    if (stale.length) return { deny: `The verifier needs fresh reports for HEAD ${head.slice(0, 7)}. Missing or stale: ${stale.map((n) => n + '.md').join(', ')}. Run those checkers first.` }
  }
  const log = await readOr($, p.log)
  const mode = h.mode ?? (String(e.prompt).match(/mode=(\w+)/)?.[1])
  await $.fs.write(p.claim, JSON.stringify({ session, expires: now + CLAIM_MS }) + '\n')
  await $.fs.write(p.log, (log ?? '') + JSON.stringify({ ts: new Date(now).toISOString(), session, agent: e.subagentType, mode, ticket: h.ticket }) + '\n')
  return {}
}

// The ship gate: a push or PR from a ticket worktree needs a GREEN verdict for its HEAD.
export async function shipGate($, contextDir, command) {
  const target = shipTarget(command)
  if (!target || !contextDir) return undefined
  let found = target.path ? ticketOfPath(contextDir, target.path) : undefined
  if (!found && target.branch) {
    const key = target.branch.match(/([A-Z]\d+-T\d+)/)?.[1]
    if (key) {
      const root = `${contextDir}/.runtime/worktrees`
      for (const entry of (await $.fs.exists(root)) ? await $.fs.list(root) : []) {
        if (await $.fs.exists(`${root}/${entry.name}/${key}`)) found = { project: entry.name, ticket: key }
      }
    }
  }
  if (!found && !target.path) found = ticketOfPath(contextDir, await $.session.cwd())
  if (!found) return undefined
  const p = ticketPaths(contextDir, found.project, found.ticket)
  const reason = shipBlock(await readOr($, p.verdict), await headOf($, p.worktree))
  return reason ? `Ship gate (${found.ticket}): ${reason}` : undefined
}

// Every research run file under context/.runtime/runs/.
export async function loadRuns($, contextDir) {
  const dir = `${contextDir}/.runtime/runs`
  if (!contextDir || !(await $.fs.exists(dir))) return []
  const out = []
  for (const f of await $.fs.list(dir)) {
    if (f.kind !== 'file' || !f.name.endsWith('.json')) continue
    const r = parseRun(await readOr($, `${dir}/${f.name}`))
    if (r) out.push(r)
  }
  return out
}

