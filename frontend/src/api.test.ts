import { expect, test, vi } from 'vitest'
import { api, Creator, flagged, problem, rank, terms } from './api'

test('avoid terms are trimmed, lowercased and unique', () => expect(terms(' Bet, bet ,,alcohol')).toEqual(['bet', 'alcohol']))
test('form problems are reported', () => {
  const s = { budget: 100, brand: ['skincare'], avoid: [], exclude: [], include: [] }
  expect(problem({ ...s, brand: [] })).toMatch('topic')
  expect(problem({ ...s, budget: 0 })).toMatch('budget')
  expect(problem(s)).toBe('')
})
test('a non-JSON server error is readable', async () => {
  vi.stubGlobal('fetch', async () => new Response('Internal Server Error', { status: 500 }))
  await expect(api('/x')).rejects.toThrow('500')
})
test('creators are searched and ranked without changing the list', () => {
  const list = [{ creator: 'A', predicted_views: 1 }, { creator: 'B', predicted_views: 2 }] as Creator[]
  expect(rank(list, 'predicted_views', '').map(c => c.creator)).toEqual(['B', 'A'])
  expect(rank(list, 'predicted_views', ' a ')).toHaveLength(1)
  expect(list[0].creator).toBe('A')
})
test('audit list keeps flagged, off-topic and avoid-term creators', () => {
  const ok = { audit: 'no unusual pattern', uses_avoid: false, topic_fit: 1 } as Creator
  expect([ok, { ...ok, audit: 'check' }, { ...ok, uses_avoid: true }, { ...ok, topic_fit: 0 }].map(flagged)).toEqual([false, true, true, true])
})
