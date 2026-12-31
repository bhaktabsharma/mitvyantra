import { expect, test, vi } from 'vitest'
import { api, problem, terms } from './api'

test('avoid terms are trimmed, lowercased and unique', () => expect(terms(' Bet, bet ,,alcohol')).toEqual(['bet', 'alcohol']))
test('form problems are reported', () => {
  const s = { budget: 100, brand: ['skincare'], avoid: [], exclude: [] }
  expect(problem({ ...s, brand: [] })).toMatch('topic')
  expect(problem({ ...s, budget: 0 })).toMatch('budget')
  expect(problem(s)).toBe('')
})
test('a non-JSON server error is readable', async () => {
  vi.stubGlobal('fetch', async () => new Response('Internal Server Error', { status: 500 }))
  await expect(api('/x')).rejects.toThrow('500')
})
