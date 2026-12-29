// The catalog: every installed plugin with its agents, skills and policy roles. The boss routes
// from it, so a new plugin needs no change to the boss (rule 13).
import type { Policy } from './policy.ts'
import { resolveAgent } from './policy.ts'

export type MdEntry = { name: string; description: string; model?: string }
export type PluginListing = { name: string; description: string; enabled: boolean; agents: MdEntry[]; skills: MdEntry[]; leads?: string[]; capabilities?: string[]; problem?: string }

/** The frontmatter fields of an agent or skill file (single-line values). */
export function frontmatter(text: string): Record<string, string> {
  const m = String(text).match(/^---\n([\s\S]*?)\n---/)
  const out: Record<string, string> = {}
  if (!m) return out
  for (const line of m[1].split('\n')) {
    const kv = line.match(/^([A-Za-z_-]+):\s*(.*)$/)
    if (kv) out[kv[1]] = kv[2].replace(/^["']|["']$/g, '').trim()
  }
  return out
}

export function parseMarketplace(text: string): { name: string; source: string; description: string }[] {
  try {
    const d = JSON.parse(text)
    return (Array.isArray(d.plugins) ? d.plugins : [])
      .filter((p: { name?: unknown; source?: unknown }) => typeof p.name === 'string' && typeof p.source === 'string')
      .map((p: { name: string; source: string; description?: string }) => ({ name: p.name, source: p.source, description: p.description ?? '' }))
  } catch {
    return []
  }
}

const short = (s: string, n: number) => (s.length > n ? s.slice(0, n - 1) + '…' : s)

/** The catalog as text for the boss: one block per enabled plugin, the routing hints first. */
export function renderCatalog(plugins: PluginListing[], policy: Policy | undefined): string {
  const lines: string[] = []
  if (policy && Object.keys(policy.capabilities).length) {
    lines.push('Routing (capabilities):')
    for (const [name, c] of Object.entries(policy.capabilities)) {
      lines.push(`- ${name}: lead ${c.lead ?? '-'}${c.skills?.length ? `, skills ${c.skills.join(', ')}` : ''}${c.when ? ` — when ${c.when}` : ''}`)
    }
    lines.push('')
  }
  for (const p of plugins) {
    lines.push(`## ${p.name}${p.enabled ? '' : ' (not enabled)'} — ${short(p.description, 110)}`)
    if (p.problem) lines.push(`PROBLEM: ${p.problem}`)
    if (p.leads?.length) lines.push(`leads: ${p.leads.join(', ')}`)
    if (p.capabilities?.length) lines.push(`capabilities: ${p.capabilities.join(', ')}`)
    if (p.agents.length) {
      lines.push('agents:')
      for (const a of p.agents) {
        const r = policy ? resolveAgent(policy, `${p.name}:${a.name}`) : undefined
        const tier = r ? ` [${r.role}, ${r.model ?? a.model ?? '?'}/${r.effort ?? '-'}]` : a.model ? ` [${a.model}]` : ''
        lines.push(`- ${p.name}:${a.name}${tier} ${short(a.description, 120)}`)
      }
    }
    if (p.skills.length) lines.push(`skills: ${p.skills.map((s) => `/${p.name}:${s.name}`).join(', ')}`)
    lines.push('')
  }
  return lines.join('\n').trim()
}
