import type { Plan } from './api'

export type Row = { label: string; then: string; now: string }

export const isUndo = (text: string) => /^\s*(undo|go back|wapas( karo)?)( please)?[.!]?\s*$/i.test(text)

const n = (x: number) => x.toLocaleString('en-IN')

export function compare(a: Plan, b: Plan): Row[] {
  const posts = (p: Plan) => new Map(p.picks.map(x => [x.creator, x.posts] as const))
  const before = posts(a), after = posts(b)
  const total = (m: Map<string, number>) => [...m.values()].reduce((sum, v) => sum + v, 0)
  const rows: Row[] = [
    { label: 'Budget', then: `₹${n(a.budget)}`, now: `₹${n(b.budget)}` },
    { label: 'Spent', then: `₹${n(a.spent)}`, now: `₹${n(b.spent)}` },
    { label: 'Creators', then: n(before.size), now: n(after.size) },
    { label: 'Posts', then: n(total(before)), now: n(total(after)) },
    { label: 'Rough views', then: n(a.rough_total_views), now: n(b.rough_total_views) }]
  for (const id of [...new Set([...before.keys(), ...after.keys()])].sort())
    if (before.get(id) !== after.get(id)) rows.push({ label: id, then: `${before.get(id) ?? 0} post(s)`, now: `${after.get(id) ?? 0} post(s)` })
  return rows
}
