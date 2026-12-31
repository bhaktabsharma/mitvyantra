export type State = { budget: number | null; brand: string[]; avoid: string[]; exclude: string[] }
export type Pick = { creator: string; posts: number; cost: number; typical_views_per_post: number; usual_views: number; range_80: [number, number]; audit: string; to_check: string }
export type Plan = { budget: number; spent: number; unspent: number; rough_total_views: number; as_of: string; solver: string; picks: Pick[] }
export type Health = { demo: boolean; model_ready: boolean; topics: string[]; notice: string }

export async function api<T>(path: string, body?: unknown): Promise<T> {
  const r = await fetch(path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : undefined)
  const j = await r.json().catch(() => null)
  if (!r.ok || !j) throw Error(typeof j?.detail === 'string' ? j.detail : `The server could not answer (${r.status}).`)
  return j
}

export const terms = (text: string) => [...new Set(text.split(',').map(t => t.trim().toLowerCase()).filter(Boolean))]

export function problem(s: State) {
  if (!s.brand.length) return 'Pick at least one topic.'
  if (!(s.budget! > 0 && s.budget! <= 1e9)) return 'Enter a budget above ₹0, up to ₹100 crore.'
  if (s.avoid.length > 20 || s.avoid.some(t => t.length > 40)) return 'Use at most 20 avoid terms of 40 characters each.'
  return ''
}
