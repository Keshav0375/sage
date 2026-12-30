// Self-check of the real context/policy.json and manifests with and without the sde factory.
// The plugin test kit cannot read outside plugins/boss. Run: node --experimental-strip-types plugins/boss/tests/test_sde_policy.mjs
import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { mergePolicy, resolveAgent, bossAsParent, decideSpawn } from '../hooks/policy.ts'

const root = new URL('../../../', import.meta.url)
const read = (p) => readFileSync(new URL(p, root), 'utf8')
const sources = JSON.parse(read('.claude-plugin/marketplace.json')).plugins
  .map((m) => ({ name: m.name, path: `${m.source.replace(/^\.\//, '')}/factory.json` }))
  .filter((m) => existsSync(new URL(m.path, root)))
  .map((m) => ({ name: m.name, enabled: true, text: read(m.path) }))
const central = JSON.parse(read('context/policy.json'))
const without = { ...central, profiles: undefined, agents: Object.fromEntries(Object.entries(central.agents).filter(([k]) => !k.startsWith('sde:'))) }
const after = mergePolicy(JSON.stringify(central), sources)
const before = mergePolicy(JSON.stringify(without), sources.filter((s) => s.name !== 'sde'))
assert.deepEqual(after.problems, {})
assert.equal(after.policy.blocked, undefined)

const types = [...new Set([...Object.keys(before.policy.agents), 'some:unknown', 'claude'])]
const decisions = (p) => [bossAsParent(p), ...types.map((t) => resolveAgent(p, t))].flatMap((parent) => types.flatMap((child) => [0, 3, 4, 5, 6].flatMap((n) => [1, 2, 3, 4].map((attempt) => {
  const d = decideSpawn(p, { child, parent, parentDepth: n, runningChildren: n, attempt })
  return `${parent.type}>${child} ${n} ${attempt} ${d.deny ? d.deny.rule : JSON.stringify(d)}`
}))))
for (const t of types) assert.deepEqual(resolveAgent(after.policy, t), resolveAgent(before.policy, t), t)
assert.deepEqual(decisions(after.policy), decisions(before.policy))

const p = after.policy
const spawn = (child, attempt = 1) => decideSpawn(p, { child, parent: { ...bossAsParent(p), spawns: [child] }, parentDepth: 0, runningChildren: 0, attempt })
assert.equal(spawn('sde:reviewer').model, 'opus')
assert.equal(spawn('sde:tester', 4).model, 'haiku')
assert.equal(spawn('sde:tester', 11).deny.rule, 'retry-limit')

const limits = new URL('factory/sde/limits.yaml', root)
if (existsSync(limits)) {
  const n = (k) => Number(readFileSync(limits, 'utf8').match(new RegExp(`^\\s*${k}:\\s*(\\d+)`, 'm'))?.[1])
  assert.equal(n('loops'), central.profiles.sde.max_attempts)
  assert.equal(n('tickets_together'), central.profiles.sde.main_max_concurrent)
} else console.log('factory/sde/limits.yaml is not there yet: loops and tickets_together not checked')
console.log(`ok: ${types.length} other agent types unchanged`)
