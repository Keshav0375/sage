// The orchestrator's budget guard. Model routing, caps and permissions moved to the boss mod
// (plugins/boss, context/policy.json); this file keeps only the session-level guard.

// Text for the next prompt when the main loop's context fill or the weekly usage passes its
// threshold, else undefined.
export function budgetGuard(
  b: { context?: number; window?: number },
  contextLimit: number,
  windowLimit: number,
): string | undefined {
  const lines: string[] = []
  if ((b.context ?? 0) >= contextLimit) {
    lines.push(`Main-loop context is ${Math.round(b.context ?? 0)}% full (limit ${contextLimit}%). Record the run state now with mcp__boss__run_update (stage, step, next action); the boss mod compacts the session by itself and the run continues. Keep agent replies short and read files by section.`)
  }
  if ((b.window ?? 0) >= windowLimit) {
    lines.push(`Weekly token use is ${Math.round(b.window ?? 0)}% (limit ${windowLimit}%). Stop starting new work and new agent runs; finish only already-running work, save progress to files, and use the remaining capacity conservatively until the weekly reset.`)
  }
  return lines.length ? lines.join('\n') : undefined
}
