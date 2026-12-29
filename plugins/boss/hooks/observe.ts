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
  [/-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)/g, '[redacted]'],
  [/\b(?:sk-[A-Za-z0-9_-]{8,}|gh[pousr]_[A-Za-z0-9]{10,}|github_pat_\w{10,}|xox[abprs]-[A-Za-z0-9-]{8,}|AKIA[0-9A-Z]{12,}|AIza[\w-]{20,}|eyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]+)/g, '[redacted]'],
  [/(\/\/[^/\s:@]+:)[^/\s@]+@/g, '$1[redacted]@'],
  [/(authorization["']?\s*[:=]\s*["']?)(?:(?:bearer|basic|token)\s+)?[^\s"',]+/gi, '$1[redacted]'],
  [/\b(bearer|basic)\s+[\w.~+/=-]{8,}/gi, '$1 [redacted]'],
  [/(--(?:password|passwd|token|secret|api-?key)[ =])("[^"]*"?|'[^']*'?|\S+)/gi, '$1[redacted]'],
  [/([\w-]*(?:api[_-]?key|token|secret|passw(?:or)?d|pwd|credential|access[_-]?key|private[_-]?key)[\w-]*["']?\s*[:=]\s*)("[^"]*"?|'[^']*'?|[^\s"',;&]+)/gi, '$1[redacted]'],
]

/** An error for the trace: secrets out first, then the first 200 characters. */
export function errorText(value: unknown): string {
  // cut first: the key patterns backtrack, and a failed command can print megabytes
  let s = String((value as { message?: string } | undefined)?.message ?? value ?? 'unknown').slice(0, 4000)
  for (const [re, to] of SECRETS) s = s.replace(re, to)
  return s.slice(0, 200)
}

/** A hash of a tool call's arguments, the same for any key order; the raw input never leaves. */
export function inputHash(call: Record<string, unknown>): string {
  const { tool: _t, tool_use_id: _i, agentId: _a, consent: _c, requestMeta: _m, ...args } = call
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
    if (abs && !abs.startsWith('/dev/')) out.push(sources ? { path: abs, sources } : { path: abs })
  }
  const segment = () => {
    while (words.length && (/^\w+=/.test(words[0]!) || ['sudo', 'command', 'time', 'nohup', 'env'].includes(words[0]!))) words.shift()
    const [first = '', ...args] = words
    words = []
    const cmd = first.split('/').pop()
    const files = args.filter((a, i) => !a.startsWith('-') && !(cmd === 'touch' && ['-t', '-d', '-r'].includes(args[i - 1]!)))
    if (cmd === 'cd') dir = absPath(args[0] ?? '', dir, home)
    else if (cmd === 'tee' || cmd === 'touch') files.forEach((f) => add(f))
    else if ((cmd === 'cp' || cmd === 'mv') && files.length > 1) add(files[files.length - 1]!, files.slice(0, -1))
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

export type Limit = { limit: 'agent_time_min' | 'agent_usd' | 'workflow_usd' | 'workflow_agents'; subject: string; used: number; cap: number }

/** The limits that just reached 80% of their cap; `warned` keeps each to one answer. */
export function nearLimits(limits: Limit[], warned: Set<string>): Limit[] {
  return limits.filter((l) => {
    const key = `${l.limit}:${l.subject}`
    if (!(l.cap > 0) || l.used < 0.8 * l.cap || warned.has(key)) return false
    warned.add(key)
    return true
  })
}
