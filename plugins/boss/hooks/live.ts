// The live strip of the chat cards: agent budget, usage limits, the plugins this chat used and an
// activity sparkline. Pure functions over this session's events; register.tsx draws the result.
import type { FactoryEvent } from './events.ts'

export type PluginUse = { name: string; calls: number }

/** The plugin behind an agent type ("builder:editor"), a skill ("researcher:research") or a plugin MCP tool ("mcp__plugin_gimme-job_playwright__x"). */
export function pluginOf(name: string | undefined): string | undefined {
  const s = String(name ?? '')
  const mcp = s.match(/^mcp__plugin_(.+?)_[^_]+__/)
  if (mcp) return mcp[1]
  return s.match(/^([A-Za-z0-9-]+):/)?.[1]
}

/** Plugins other than `self` that this session's agents, tools and skills used, most used first. */
export function pluginUses(events: FactoryEvent[], self = 'boss'): PluginUse[] {
  const c: Record<string, number> = {}
  const add = (n: unknown) => {
    const p = pluginOf(typeof n === 'string' ? n : undefined)
    if (p && p !== self) c[p] = (c[p] ?? 0) + 1
  }
  for (const e of events) {
    if (e.type === 'worker.started') add(e.agent_type)
    else if (e.type === 'tool.called') add(e.data?.skill ?? e.data?.tool)
  }
  return Object.entries(c).sort((a, b) => b[1] - a[1]).map(([name, calls]) => ({ name, calls }))
}

/** Events per bucket for the last `buckets` buckets of `stepMs`, oldest first. */
export function activity(events: FactoryEvent[], now: number, buckets = 30, stepMs = 60_000): number[] {
  const out = new Array(buckets).fill(0)
  const start = now - buckets * stepMs
  for (const e of events) {
    if (e.type === 'worker.progress') continue // a timer tick is not activity
    const t = Date.parse(e.ts)
    if (t >= start && t <= now) out[Math.min(buckets - 1, Math.floor((t - start) / stepMs))]++
  }
  return out
}

const GLYPHS = '▁▂▃▄▅▆▇█'

/** A sparkline: one glyph per value, scaled to the largest. */
export function spark(xs: number[]): string {
  const max = Math.max(1, ...xs)
  return xs.map((x) => GLYPHS[x ? Math.max(1, Math.round((x / max) * 7)) : 0]).join('')
}

/** The activity chart for surfaces that draw SVG: grid, glowing area, line and a pulse on the latest minute. */
export function activitySvg(xs: number[], color = '#D97757'): string {
  const W = 600, H = 64, n = Math.max(2, xs.length), max = Math.max(1, ...xs)
  const pts = xs.map((x, i) => [(i / (n - 1)) * W, H - 3 - (x / max) * (H - 12)])
  const line = pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' ')
  const [lx, ly] = pts[pts.length - 1] ?? [W, H - 3]
  const grid = [1, 2, 3].map((i) => `<line x1="0" x2="${W}" y1="${(H * i) / 4}" y2="${(H * i) / 4}"/>`).join('')
    + Array.from({ length: Math.floor((n - 1) / 5) }, (_, i) => `<line y1="0" y2="${H}" x1="${(((i + 1) * 5) / (n - 1)) * W}" x2="${(((i + 1) * 5) / (n - 1)) * W}"/>`).join('')
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">`
    + `<defs><linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${color}" stop-opacity=".45"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></linearGradient>`
    + `<filter id="g"><feGaussianBlur stdDeviation="2.5"/></filter></defs>`
    + `<g stroke="${color}" stroke-opacity=".14" stroke-width="1" stroke-dasharray="2 4">${grid}</g>`
    + `<polygon points="0,${H} ${line} ${W},${H}" fill="url(#a)"/>`
    + `<polyline points="${line}" fill="none" stroke="${color}" stroke-width="4" stroke-opacity=".5" filter="url(#g)"/>`
    + `<polyline points="${line}" fill="none" stroke="${color}" stroke-width="1.6" stroke-linejoin="round"/>`
    + `<circle cx="${lx.toFixed(1)}" cy="${ly.toFixed(1)}" r="3" fill="${color}"><animate attributeName="r" values="2.5;6;2.5" dur="1.6s" repeatCount="indefinite"/><animate attributeName="opacity" values="1;.35;1" dur="1.6s" repeatCount="indefinite"/></circle>`
    + `</svg>`
}

export type SvgText = { size?: number; color?: string; face?: 'serif' | 'cursive'; italic?: boolean; bold?: boolean }

const FACES = { serif: "Copernicus, 'Tiempos Text', Tiempos, Georgia, serif", cursive: 'cursive' }

/** One line of text as SVG, for surfaces whose Text has no font face: the claude.ai serif, or cursive. */
export function textSvg(text: string, o: SvgText = {}): { source: string; width: number; height: number } {
  const { size = 13, color = '#c8c8c8', face = 'serif', italic = false, bold = false } = o
  const t = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  // textLength fits the text to the guessed width (measured: cursive 0.40em, serif 0.5em a character), so no gap follows it; `slice` crops the right end, not squeezes, when a box draws it narrower.
  const width = Math.ceil(text.length * size * (face === 'cursive' ? 0.42 : bold ? 0.55 : 0.5)) + 4, height = Math.ceil(size * 1.5)
  return { width, height, source: `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" preserveAspectRatio="xMinYMid slice"><text x="0" y="${Math.round(size * 1.1)}" textLength="${width - 4}" lengthAdjust="spacingAndGlyphs" font-family="${FACES[face]}" font-style="${italic ? 'italic' : 'normal'}" font-weight="${bold ? 600 : 400}" font-size="${size}" fill="${color}">${t}</text></svg>` }
}
