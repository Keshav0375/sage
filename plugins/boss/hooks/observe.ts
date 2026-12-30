// What the trace observes beyond the plain events: hashes, redaction, loops, Bash write targets and
// limit warnings. Pure functions only; register.tsx does the reading and writing.

/** FNV-1a, 8 hex characters: enough to tell two prompts or inputs apart. */
export function shortHash(text: string): string {
  let h = 0x811c9dc5
  for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 0x01000193)
  return (h >>> 0).toString(16).padStart(8, '0')
}

// shortcut: known token shapes and secret-named keys only; an unnamed random string passes. Add its shape here.
const SECRETS: [RegExp, string][] = [
  [/-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY(?: BLOCK)?-----|$)/g, '[redacted]'],
  [/\b(?:sk-[A-Za-z0-9_-]{8,}|(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{8,}|whsec_[\w+/=]{8,}|npm_[A-Za-z0-9]{10,}|hf_[A-Za-z0-9]{10,}|gh[pousr]_[A-Za-z0-9]{10,}|github_pat_\w{10,}|xox[abprs]-[A-Za-z0-9-]{8,}|A[KS]IA[0-9A-Z]{12,}|AIza[\w-]{20,}|eyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]+)/g, '[redacted]'],
  // URL passwords (which may hold "@"), then a lone token before the host
  [/(\/\/[^/\s:@"']*:)[^/\s"']*@/g, '$1[redacted]@'],
  [/(\/\/)[^/\s:@"'[\]]+@/g, '$1[redacted]@'],
  [/((?:^|\s)(?:-u|--user)(?:\s+|=)?["']?[^\s:"']+:)[^\s"']+/g, '$1[redacted]'],
  [/(\b(?:mysql|mariadb)\w*\b[^\n|;&]*?\s-p)(?!\s)("[^"]*"?|'[^']*'?|\S+)/g, '$1[redacted]'],
  // -p means a password only for these; mkdir -p and ssh -p 22 stay readable
  [/(\b(?:(?:docker|podman)\s+login\b[^\n|;&]*?\s-p|sshpass\s+(?:-v\s+)?-p)[\s=]*)("[^"]*"?|'[^']*'?|\S+)/g, '$1[redacted]'],
  [/(cookie["']?\s*:\s*)[^\n"'\\]+/gi, '$1[redacted]'],
  [/\b(sig=)[^&\s"';]+/gi, '$1[redacted]'],
  [/(authorization["']?\s*[:=]\s*["']?)(?:(?:bearer|basic|token)\s+)?[^\s"',]+/gi, '$1[redacted]'],
  [/\b(bearer|basic)\s+[\w.~+/=-]{8,}/gi, '$1 [redacted]'],
  [/(--(?:password|passwd|token|secret|api-?key)[ =])("[^"]*"?|'[^']*'?|\S+)/gi, '$1[redacted]'],
  // the value may sit in escaped quotes, as in JSON inside a string
  [/(?<![\w-])([\w-]*(?:api[_-]?key|token|secret|passw(?:or)?d|passphrase|[_-]pass(?![a-z])|pwd|credential|access[_-]?key|account[_-]?key|private[_-]?key)[\w-]*(?:\\*["'])?\s*[:=]\s*)(\\+["'][^"'\\]*(?:\\+["'])?|"[^"]*"?|'[^']*'?|[^\s"',;&]+)/gi, '$1[redacted]'],
]

/** The text with each known secret shape replaced. */
export function redact(text: string): string {
  let s = text
  for (const [re, to] of SECRETS) s = s.replace(re, to)
  return s
}

/** A long text redacted and then cut, so no half secret stays at the cut. */
export function redactCut(text: string, max = 20_000): string {
  // the key patterns backtrack, so only a window is read; its last word may be half a secret, so it goes
  const long = text.length > 2 * max
  const s = redact(long ? text.slice(0, 2 * max).replace(/\S+$/, '') : text)
  return long || s.length > max ? `${s.slice(0, max)}\n[cut]` : s
}

/** An error for the trace: secrets out first, then the first 200 characters. */
export function errorText(value: unknown): string {
  let s: string
  try {
    s = String((value as { message?: string } | undefined)?.message ?? value ?? 'unknown')
  } catch {
    return 'unprintable error'
  }
  // cut first: the key patterns backtrack, and a failed command can print megabytes. The last word of a
  // cut text may be half a secret that no pattern knows, so it goes.
  if (s.length > 1000) s = s.slice(0, 1000).replace(/\S+$/, '…')
  return redact(s).slice(0, 200)
}

/**
 * The part of a failed tool call that may be traced. A command's output and an edit's strings are file
 * content: for Bash only the exit code or error class and, where stderr is apart, its first line.
 */
export function toolError(tool: string, failure: unknown): string {
  const f = failure as { message?: unknown; text?: unknown; result?: unknown; code?: unknown; stderr?: unknown; name?: string } | undefined
  const r = (f?.result && typeof f.result === 'object' ? f.result : f) as typeof f
  const text = [f?.message, f?.text, f?.result, failure].find((x): x is string => typeof x === 'string') ?? ''
  if (tool === 'Bash') {
    const code = text.match(/\bexit (?:code|status):? (\d+)/i)?.[1] ?? (typeof r?.code === 'number' ? r.code : undefined)
    // only without an exit code: a command that ran may print "Permission denied" itself
    const refused = /permission (to use|for this|.{0,40}denied)|requires approval|tool use was rejected|was blocked\. For security|requested permissions/i.test(text)
    const kind = code !== undefined ? `exit code ${code}` : refused ? 'permission denied' : /timed out|timeout/i.test(text) ? 'timed out' : /interrupt|abort/i.test(text) ? 'interrupted' : (text.match(/^(?:<\w+>)?\s*(\w*Error)\b/)?.[1] ?? (f?.name || 'error'))
    const line = typeof r?.stderr === 'string' ? r.stderr.trim().split('\n')[0] : ''
    return errorText(line ? `${kind}: ${line}` : kind)
  }
  return errorText(tool === 'Edit' || tool === 'Write' ? (text || 'error').replace(/(String:)[\s\S]*/, '$1') : text || failure)
}

/** A hash of a tool call's arguments, the same for any key order; the raw input never leaves. */
export function inputHash(call: Record<string, unknown>): string {
  const { tool, tool_use_id: _i, agentId: _a, consent: _c, requestMeta: _m, ...args } = call
  // the model words the same command anew each time
  if (tool === 'Bash') delete args.description
  return shortHash(JSON.stringify(args, (_k, v) => (v && typeof v === 'object' && !Array.isArray(v) ? Object.fromEntries(Object.entries(v).sort(([a], [b]) => a.localeCompare(b))) : v)))
}

export type LoopState = { recent: string[]; flagged: Set<string> }

/** The repeat count when this call starts a loop: the same key 3 times in the last 10. One answer per loop. */
export function loopStep(s: LoopState, key: string): number | undefined {
  s.recent.push(key)
  if (s.recent.length > 10) s.recent.shift()
  const count = (k: string) => s.recent.filter((x) => x === k).length
  for (const k of s.flagged) if (count(k) < 3) s.flagged.delete(k)
  if (count(key) < 3 || s.flagged.has(key)) return undefined
  s.flagged.add(key)
  return count(key)
}

export type BashTarget = { path: string; sources?: string[] }

type Token = { word: string } | { op: string }

function tokens(command: string): Token[] {
  // heredoc bodies are data, not commands
  const lines: string[] = []
  let end: string | undefined
  for (const line of command.split('\n')) {
    if (end !== undefined) {
      if (line.trim() === end) end = undefined
      continue
    }
    lines.push(line)
    end = line.match(/(?<!<)<<(?!<)-?\s*['"]?([A-Za-z_]\w*)/)?.[1]
  }
  const s = lines.join('\n')
  const out: Token[] = []
  let word: string | undefined
  const push = () => {
    if (word !== undefined) out.push({ word })
    word = undefined
  }
  for (let i = 0; i < s.length; i++) {
    const c = s[i]
    if (c === "'") {
      const j = s.indexOf("'", i + 1)
      word = (word ?? '') + s.slice(i + 1, j < 0 ? s.length : j)
      i = j < 0 ? s.length : j
    } else if (c === '"') {
      word ??= ''
      for (i++; i < s.length && s[i] !== '"'; i++) word += s[i] === '\\' && '"\\$`'.includes(s[i + 1] ?? ' ') ? s[++i] : s[i]
    } else if (c === '\\') {
      if (s[++i] !== '\n') word = (word ?? '') + (s[i] ?? '')
    } else if (c === '#' && word === undefined) {
      while (i + 1 < s.length && s[i + 1] !== '\n') i++
    } else if (c === ' ' || c === '\t') push()
    else if (';|&()<>\n'.includes(c!)) {
      const op = s.slice(i).match(/^(&>>|&>|>>|>&|>\||<<<|<<|&&|\|\||[;|&()<>\n])/)![0]
      if (op[0] === '>' && /^\d+$/.test(word ?? '')) word = undefined // the file descriptor of 2>
      push()
      out.push({ op })
      i += op.length - 1
    } else word = (word ?? '') + c
  }
  push()
  return out
}

/** An absolute path with `.` and `..` folded; undefined when the shell would have to expand it. */
export function absPath(path: string, cwd: string | undefined, home: string | undefined): string | undefined {
  if (!path || /[$`*?]/.test(path)) return undefined
  let p = path === '~' || path.startsWith('~/') ? (home ? home + path.slice(1) : '') : path
  if (p.startsWith('~') || !p) return undefined
  if (!p.startsWith('/')) {
    if (!cwd) return undefined
    p = `${cwd}/${p}`
  }
  const parts: string[] = []
  for (const part of p.split('/')) {
    if (part === '..') parts.pop()
    else if (part && part !== '.') parts.push(part)
  }
  return `/${parts.join('/')}`
}

// shortcut: redirects, tee, sed -i, cp, mv and touch with literal paths only. Files written by a
// script (python, node, make), an installer, git, variables, globs or a background job are not seen,
// nor the files inside a directory that is copied or moved as a whole.
/** The files a Bash command may write; the caller confirms on disk that each one changed. */
export function bashTargets(command: string, cwd: string, home?: string): BashTarget[] {
  const out: BashTarget[] = []
  let dir: string | undefined = cwd
  let words: string[] = []
  let redirect = ''
  const add = (path: string, sources?: string[]) => {
    const abs = absPath(path, dir, home)
    // scratch and device files are not artifacts
    if (abs && !/^\/(dev|tmp|private\/tmp)(\/|$)/.test(abs)) out.push(sources ? { path: abs, sources } : { path: abs })
  }
  const segment = () => {
    while (words.length && (/^\w+=/.test(words[0]!) || ['sudo', 'command', 'time', 'nohup', 'env'].includes(words[0]!))) words.shift()
    const [first = '', ...args] = words
    words = []
    const cmd = first.split('/').pop()
    const files = args.filter((a, i) => !a.startsWith('-') && !(cmd === 'touch' && ['-t', '-d', '-r'].includes(args[i - 1]!)))
    if (cmd === 'cd') dir = absPath(args[0] ?? '', dir, home)
    else if (cmd === 'tee' || cmd === 'touch') files.forEach((f) => add(f))
    else if (cmd === 'cp' || cmd === 'mv') {
      // -t DIR (also -rtDIR and --target-directory) names the destination first
      const at = args.findIndex((a) => /^(-[a-zA-Z]*?t|--target-directory(=|$))/.test(a))
      const inline = at < 0 ? '' : args[at]!.replace(/^(-[a-zA-Z]*?t|--target-directory=?)/, '')
      const target = at < 0 ? undefined : inline || args[at + 1]
      if (target) {
        const sources = args.filter((a, i) => !a.startsWith('-') && !(i === at + 1 && !inline))
        if (sources.length) add(target, sources)
      } else if (files.length > 1) add(files[files.length - 1]!, files.slice(0, -1))
    }
    else if (cmd === 'sed' && args.some((a) => /^(-[a-zA-Z]*i|--in-place)/.test(a))) {
      let script = args.some((a) => a === '-e' || a === '-f')
      for (let i = 0; i < args.length; i++) {
        const a = args[i]!
        if (a === '-e' || a === '-f') i++
        else if (a.startsWith('-') || a === '') continue
        else if (!script) script = true
        else add(a)
      }
    }
  }
  for (const t of tokens(command)) {
    if ('word' in t) {
      if (!redirect) words.push(t.word)
      else if (redirect.includes('>') && !(redirect === '>&' && /^(\d+|-)$/.test(t.word))) add(t.word)
      redirect = ''
    } else if (/[<>]/.test(t.op)) redirect = t.op
    else segment()
  }
  segment()
  return out
}

export type Limit = { limit: 'agent_time_min' | 'agent_usd' | 'workflow_usd' | 'workflow_agents'; subject: string; used: number; cap: number; at?: number }

/** The limits that just reached `at`, or 80% of their cap; `warned` keeps each to one answer. */
export function nearLimits(limits: Limit[], warned: Set<string>): Limit[] {
  return limits.filter((l) => {
    const key = `${l.limit}:${l.subject}`
    if (!(l.cap > 0) || l.used < (l.at || 0.8 * l.cap) || warned.has(key)) return false
    warned.add(key)
    return true
  })
}
