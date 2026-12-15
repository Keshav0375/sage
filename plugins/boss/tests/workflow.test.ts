import { expect, test } from 'claude-code/testing'
import { startWorkflow, updateStep, completeWorkflow, addStep, cancelWorkflow, priorAttempts, resumeBlock, parseWorkflow, newWorkflowId, requestApproval, resolveApproval } from '../hooks/workflow.ts'
import type { Workflow } from '../hooks/workflow.ts'

const NOW = new Date('2026-11-29T18:00:00Z')
const CHECKERS = ['researcher:skeptic', 'builder:verifier']

function wf(): Workflow {
  const w = startWorkflow({ goal: 'research RAG evals', project: 'finadvisor', done_when: ['5 sources'], steps: [{ id: 'research', owner: 'boss:researcher' }, { title: 'Design arch', owner: 'boss:designer' }] }, 'wf-1', 's1', 2, NOW)
  if ('error' in w) throw new Error(w.error)
  return w
}

const agent = (id: string, type: string, extra = {}) => ({ id, type, role: 'worker', depth: 2, attempt: 1, started: 0, status: 'completed' as const, usd: 0, tokens: 0, step: 'research', ...extra })

test('start needs a goal, done_when (the scope gate) and steps', () => {
  expect(startWorkflow({ goal: '' }, 'x', 's', 1, NOW)).toHaveProperty('error')
  expect(startWorkflow({ goal: 'g', steps: [{ id: 'a' }] }, 'x', 's', 1, NOW)).toHaveProperty('error')
  expect(startWorkflow({ goal: 'g', done_when: ['d'] }, 'x', 's', 1, NOW)).toHaveProperty('error')
  const w = wf()
  expect(w.steps.map((s) => s.id)).toEqual(['research', 'design-arch'])
  expect(w.next).toContain('research')
  expect(w.policy_version).toBe(2)
})

test('no agent declares its own success', () => {
  let w = wf()
  w = { ...w, agents: { a1: agent('a1', 'researcher:web-scout'), a2: agent('a2', 'researcher:skeptic'), a3: agent('a3', 'researcher:skeptic', { status: 'running' }), a4: agent('a4', 'researcher:skeptic', { verdict: 'failed' }), a5: agent('a5', 'researcher:skeptic', { step: 'design-arch' }) } }
  const up = (v?: string, artifacts = ['context/p/library/index.md'], makers: string[] = []) => updateStep(w, { step: 'research', status: 'done', verified_by: v, artifacts }, CHECKERS, NOW, makers)
  expect((up(undefined) as { error: string }).error).toContain('verified_by')
  expect((up('a1') as { error: string }).error).toContain('not a checker')
  expect((up('zz') as { error: string }).error).toContain('not an agent')
  expect((up('a3') as { error: string }).error).toContain('complete first')
  expect((up('a4') as { error: string }).error).toContain('FAILED')
  expect((up('a5') as { error: string }).error).toContain('design-arch')
  expect((up('a2', ['x'], ['a2']) as { error: string }).error).toContain('maker')
  expect((up('a2', []) as { error: string }).error).toContain('no artifacts')
  const ok = up('a2') as Workflow
  expect(ok.steps[0]).toMatchObject({ status: 'done', verified_by: 'a2' })
  expect(ok.next).toContain('design-arch')
  expect((updateStep(w, { step: 'research', status: 'done', verified_by: 'user', artifacts: ['a'] }, CHECKERS, NOW) as Workflow).steps[0].status).toBe('done')
})

test('a failed step needs a reason; unknown steps are named', () => {
  const w = wf()
  expect(updateStep(w, { step: 'research', status: 'failed' }, CHECKERS, NOW)).toHaveProperty('error')
  expect((updateStep(w, { step: 'nope', status: 'running' }, CHECKERS, NOW) as { error: string }).error).toContain('research, design-arch')
  expect((updateStep(w, { step: 'research', status: 'failed', reason: 'no sources' }, CHECKERS, NOW) as Workflow).steps[0].reason).toBe('no sources')
})

test('complete only when every step is done or skipped; cancel blocks updates', () => {
  let w = wf()
  expect((completeWorkflow(w, NOW) as { error: string }).error).toContain('research (pending)')
  w = updateStep(w, { step: 'research', status: 'done', verified_by: 'user', artifacts: ['a'] }, CHECKERS, NOW) as Workflow
  w = updateStep(w, { step: 'design-arch', status: 'skipped' }, CHECKERS, NOW) as Workflow
  expect((completeWorkflow(w, NOW) as Workflow).status).toBe('done')
  const c = cancelWorkflow(wf(), 'user said stop', NOW)
  expect(updateStep(c, { step: 'research', status: 'running' }, CHECKERS, NOW)).toHaveProperty('error')
  expect((addStep(wf(), { title: 'Plan' }, NOW) as Workflow).steps.map((s) => s.id)).toContain('plan')
})

test('attempts, approvals, resume block, parsing and ids', () => {
  let w = wf()
  w = { ...w, agents: { a1: agent('a1', 'researcher:web-scout'), a2: agent('a2', 'researcher:web-scout', { status: 'failed' }), a3: agent('a3', 'researcher:web-scout', { status: 'time_out' }) } }
  expect(priorAttempts(w, 'research', 'researcher:web-scout')).toBe(2) // a completed worker on another task is not a retry
  expect(priorAttempts(w, undefined, 'researcher:web-scout')).toBe(0)
  w = requestApproval(w, 'raise the budget?', NOW)
  expect(w.status).toBe('waiting_user')
  expect(resumeBlock(w)).toContain('waiting for the user: raise the budget?')
  w = resolveApproval(w, 'yes', NOW)
  expect(w.status).toBe('active')
  expect(resumeBlock(w)).toContain('NEXT: step research')
  expect(parseWorkflow(JSON.stringify(w))?.id).toBe('wf-1')
  expect(parseWorkflow('nope')).toBeUndefined()
  expect(newWorkflowId(new Date(2026, 10, 29, 9, 5), 0.5)).toBe('wf-20261129-0905-7fff')
})
