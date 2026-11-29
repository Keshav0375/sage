export type BossRow = { label: string; value: string; tone?: 'success' | 'error' | 'warning' | 'subtle' | 'claude'; bar?: string }
export type BossCard = { kind: string; title: string; rows: BossRow[]; foot?: string }
export type BossBand = { workflow: string; goal: string; step?: string; status: string; running: number; agents: number; usd: number; cap: number }
export type BossBoard = { updated: string; days: number; cards: BossCard[]; feed: { ts: string; text: string }[] }

declare module 'claude-code' {
  interface PluginState {
    boss: {
      band: Shaped<BossBand | null>
      cards: Shaped<Record<string, BossCard>>
      board: Shaped<BossBoard | null>
      cmd: Shaped<Record<string, BossCard[]>>
    }
  }
}
