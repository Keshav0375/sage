// Cost accounting: each model request is priced from the policy table by model family.
import type { Price } from './policy.ts'

export type Usage = { input: number; output: number; cacheRead: number; cacheWrite: number }

export const emptyUsage = (): Usage => ({ input: 0, output: 0, cacheRead: 0, cacheWrite: 0 })

export const addUsage = (a: Usage, b: Partial<Usage>): Usage => ({
  input: a.input + (b.input ?? 0),
  output: a.output + (b.output ?? 0),
  cacheRead: a.cacheRead + (b.cacheRead ?? 0),
  cacheWrite: a.cacheWrite + (b.cacheWrite ?? 0),
})

export const totalTokens = (u: Usage): number => u.input + u.output + u.cacheRead + u.cacheWrite

/** The price key whose name is in the model id (`claude-haiku-5-5` → `haiku`); undefined if none. */
export function familyOf(prices: Record<string, Price>, model: string | undefined): string | undefined {
  if (!model) return undefined
  const m = model.toLowerCase()
  return Object.keys(prices).sort((a, b) => b.length - a.length).find((k) => m.includes(k.toLowerCase()))
}

export function usdOf(prices: Record<string, Price>, model: string | undefined, u: Partial<Usage>): number {
  const fam = familyOf(prices, model)
  if (!fam) return 0
  const p = prices[fam]
  return ((u.input ?? 0) * p.input + (u.output ?? 0) * p.output + (u.cacheRead ?? 0) * p.cache_read + (u.cacheWrite ?? 0) * p.cache_write) / 1_000_000
}

/** The usage of one model response as the engine reports it. */
export function usageOfStep(r: { usage?: Record<string, number | undefined> } | undefined): Usage | undefined {
  const u = r?.usage
  if (!u) return undefined
  return {
    input: u.input_tokens ?? 0,
    output: u.output_tokens ?? 0,
    cacheRead: u.cache_read_input_tokens ?? 0,
    cacheWrite: u.cache_creation_input_tokens ?? 0,
  }
}

export const money = (usd: number): string => (usd >= 100 ? `$${usd.toFixed(0)}` : usd >= 1 ? `$${usd.toFixed(2)}` : `$${usd.toFixed(3)}`)

export function compact(n: number): string {
  if (n >= 1e9) return `${(n / 1e9).toFixed(1)}B`
  if (n >= 1e6) return `${(n / 1e6).toFixed(1)}M`
  if (n >= 1e3) return `${(n / 1e3).toFixed(1)}k`
  return String(Math.round(n))
}
