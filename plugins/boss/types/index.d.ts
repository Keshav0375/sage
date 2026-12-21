export type BossRow = { label: string; value: string; tone?: 'success' | 'error' | 'warning' | 'subtle' | 'claude'; bar?: string; share?: number }
export type BossCard = { kind: string; title: string; rows: BossRow[]; foot?: string }
export type BossBand = { workflow: string; goal: string; step?: string; status: string; running: number; agents: number; usd: number; cap: number }
export type BossLive = { updated: string; agents: number; maxAgents: number; scope: 'workflow' | 'session'; running: number; limits: { kind: string; percent: number }[]; context?: number; plugins: { name: string; calls: number }[]; activity: number[] }
export type BossBoard = { updated: string; days: number; cards: BossCard[]; feed: { ts: string; text: string }[] }

declare module 'claude-code' {
  interface PluginState {
    boss: {
      band: Shaped<BossBand | null>
      cards: Shaped<Record<string, BossCard>>
      board: Shaped<BossBoard | null>
      live: Shaped<BossLive | null>
    }
  }
}
