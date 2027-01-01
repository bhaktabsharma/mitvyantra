import { expect, test } from 'vitest'
import type { Plan } from './api'
import { compare, isUndo } from './compare'

const plan = (budget: number, picks: [string, number][]) =>
  ({ budget, spent: budget, rough_total_views: 1000, picks: picks.map(([creator, posts]) => ({ creator, posts })) }) as unknown as Plan

test('lists totals and only the creators that changed', () => {
  const rows = compare(plan(1000000, [['C001', 1], ['C002', 2]]), plan(600000, [['C001', 1], ['C003', 1]]))
  expect(rows[0]).toEqual({ label: 'Budget', then: '₹10,00,000', now: '₹6,00,000' })
  expect(rows.map(r => r.label).filter(l => l.startsWith('C0'))).toEqual(['C002', 'C003'])
})

test('recognises undo only as a whole message', () => {
  expect([isUndo('Undo'), isUndo('wapas karo'), isUndo('undo the removal of C002')]).toEqual([true, true, false])
})
