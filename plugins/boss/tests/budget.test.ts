import { expect, test } from 'claude-code/testing'
import { budgetGuard } from '../hooks/budget.ts'

test('budget guard speaks only past a threshold', () => {
  expect(budgetGuard({ context: 30, window: 10 }, 50, 90)).toBeUndefined()
  expect(budgetGuard({ context: 62, window: 10 }, 50, 90)).toContain('run_update')
  expect(budgetGuard({ context: 10, window: 89 }, 50, 90)).toBeUndefined()
  expect(budgetGuard({ context: 10, window: 90 }, 50, 90)).toContain('Stop starting new work')
  expect(budgetGuard({}, 50, 90)).toBeUndefined()
})
