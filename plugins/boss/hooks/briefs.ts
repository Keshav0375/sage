// The brief lint: the prompt a parent wrote for one task, checked before the child starts.
// Pure functions only; register.tsx reads the disk. The standard the messages point to:
// plugins/factory/skills/software-factory/references/briefs.md.
import { briefGaps } from './policy.ts'
import type { Effort } from './policy.ts'

export type Finding = { rule: string; message: string }
export type Lint = { refuse: Finding[]; warn: Finding[] }
export type LintContext = {
  type: string
  attempt: number
  required?: string[]
  want?: { model?: string; effort?: Effort }
  /** Input paths the caller did not find on disk (`inputPaths`). */
  missing?: string[]
}

/** Agents of the engine: their prompts follow no standard. */
export const BUILT_IN = ['Explore', 'claude-code-guide', 'statusline-setup']

const MAX_CHARS = 6000
const MAX_CHECKS = 6

// what templates/brief.md leaves for the parent to fill; any other braces may be literal text
const TEMPLATE_TOKENS = [
  '{workflow id}', '{step id}', '{1}', '{worker agent type}', '{haiku | sonnet | opus —', '{low | medium | high —',
  '{usd}', '{minutes}', '{one sentence: the result, not the method}', '{what the result is for}', '{retry only:',
  '{path}', '{what to take from it}', '{the one path to write}', '{numbered steps, only when the way matters}',
  '{limits}', '{what not to touch}', '{only when the format is hard to describe}', '{check a checker can run}',
  '{check}', '{what to do when an input is missing or facts conflict}',
]
// the bullet and `key:` before a line's value
const LEAD = /^[ \t]*(?:(?:[-*]|\d+\.)[ \t]+)?(?:[a-z][\w-]*:[ \t]*)?/
const HEADER_VALUE = /\b(?:workflow|step|attempt|model|effort|role|budget):[ \t]*(\{[^{}\n]*\}|<[^<>\n]*>)/g
const VAGUE = /\b(good|properly|as needed|appropriate(?:ly)?|reasonabl[ey]|nicely)\b/i
// what makes a done-when item checkable: a command, a file, a measured number or an observable verb.
// A "/" or a digit alone says nothing: "all cases/scenarios", "2 cases".
const CHECKABLE = /`|\/\S*\.\w|\.(?:tsx?|jsx?|md|json|py|toml|ya?ml|sh|txt)\b|(?:[<>=]|\b(?:under|over|below|above|within|at (?:least|most))\b)\s*\$?\d|\d\s*(?:%|(?:ms|s|min|[KMG]B|usd|lines?|items?|rows?|files?|errors?|failures?)\b)|\b(?:tests?|pass(?:es)?|exits?|prints?|lists?|contains?|matches|exists)\b/i

/** The lines of one `key:` section: the rest of its line, then the lines below up to the next key. */
function section(prompt: string, key: string): string[] {
  const lines = prompt.split('\n')
  const i = lines.findIndex((l) => l.startsWith(`${key}:`))
  if (i < 0) return []
  const first = lines[i]!.slice(key.length + 1).trim()
  const out = first ? [first] : []
  for (const line of lines.slice(i + 1)) {
    if (/^([a-z][\w-]*:(\s|$)|#)/.test(line) || (!line.trim() && out.length)) break
    if (line.trim()) out.push(line)
  }
  return out
}

/** The paths the `inputs:` section names: the first word of each item, when it looks like a path. */
export function inputPaths(prompt: string): string[] {
  const out = section(prompt, 'inputs').map((l) => {
    const word = l.trim().replace(/^([-*]|\d+\.)\s+/, '').split(/\s/)[0]!
    return word.replace(/^`|[`,;:.)]+$/g, '').replace(/(#|:\d).*$/, '')
  })
  return [...new Set(out.filter((p) => /^[\w./@-]+$/.test(p) && p.includes('/')))].slice(0, 20)
}

export function briefLint(prompt: string, ctx: LintContext): Lint {
  const out: Lint = { refuse: [], warn: [] }
  const refuse = (rule: string, message: string) => out.refuse.push({ rule, message })
  const warn = (rule: string, message: string) => out.warn.push({ rule, message })
  const gaps = briefGaps(ctx.required ?? [], prompt, ctx.want ?? {})
  if (gaps.length) refuse('missing-line', `Missing ${gaps.map((g) => `"${g}:"`).join(', ')}. Add each line with a value for this task.`)
  if (BUILT_IN.includes(ctx.type)) return out

  // text in code (fenced, indented or in backticks) talks about a placeholder; it is not one left in
  const bare = prompt.replace(/^[ \t]*(```|~~~)(?![^\n]*\1)[\s\S]*?(?:^[ \t]*\1|(?![\s\S]))/gm, '').replace(/^(?: {4}|\t).*$/gm, '').replace(/`[^`\n]*`/g, '')
  const lines = bare.split('\n')
  const values = lines.map((l) => l.replace(LEAD, ''))
  const headers = lines.slice(0, 8).flatMap((l) => [...l.matchAll(HEADER_VALUE)].map((m) => m[1]!))
  const found = [...values, ...headers]
  const left = TEMPLATE_TOKENS.find((t) => found.some((v) => v.startsWith(t)))
  if (left) refuse('placeholder', `The template placeholder ${left} is left in the brief. Replace it with the value for this task, or delete the line. If it is literal text, put it in backticks.`)
  const other = left ? undefined : (values.map((v) => v.match(/^\{[^{}"'\n]+\}(?=\s|:|$)/)?.[0]).find(Boolean) ?? headers[0])
  if (other) warn('maybe-placeholder', `${other.slice(0, 60)} may be a placeholder left in. Fill it, or put literal text in backticks.`)
  if (ctx.attempt > 1 && briefGaps(['previous'], prompt, {}).length) {
    // a warning, not a refusal: 13.7% of the briefs that worked (177 of 1292) were retries with no such line
    warn('retry-previous', `This is attempt ${ctx.attempt} and the brief has no "previous:" line. Add "previous: <what the last try failed on, and what to change now>".`)
  }

  const has = (key: string) => new RegExp(`^(#+[ \\t]*|\\*\\*)?${key}s?\\b[^\\n]{0,30}?(:|\\*\\*|$)`, 'im').test(prompt)
  if (!has('output')) warn('no-output', 'No "output:" line. Name the one path to write, or say what the reply must hold.')
  if (!has('input')) warn('no-inputs', 'No "inputs:" line. List each path to read and what to take from it.')
  if (ctx.missing?.length) warn('missing-path', `Input not found: ${ctx.missing.slice(0, 5).join(', ')}. Give a path from the harness root or an absolute path.`)
  const checks = section(prompt, 'done-when')
  const vague = checks.find((c) => VAGUE.test(c) && !CHECKABLE.test(c))
  if (vague) warn('vague-check', `"${vague.trim().slice(0, 80)}" cannot be checked. Name the command, test, file or number that shows it.`)
  const items = checks.filter((c) => /^\s{0,2}([-*]|\d+\.)\s/.test(c)).length
  if (items > MAX_CHECKS) warn('too-many-checks', `${items} done-when items (limit ${MAX_CHECKS}). Merge them, or split the task.`)
  if (prompt.length > MAX_CHARS) warn('long-brief', `The brief has ${prompt.length} characters (limit ${MAX_CHARS}). Put the detail in a file and pass its path.`)
  const pasted = (prompt.match(/```[\s\S]*?```/g) ?? []).some((b) => b.split('\n').length > 40) || (prompt.match(/^(User|Human|Assistant):/gm)?.length ?? 0) >= 3 || /<pasted_content/.test(prompt) || /(^>.*\n){30}/m.test(prompt)
  if (pasted) warn('pasted-text', 'The brief holds a long pasted chat or file. Save it as a file and pass the path with what to take from it.')
  return out
}
