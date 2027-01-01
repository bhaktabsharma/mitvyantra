export type State = { budget: number | null; brand: string[]; avoid: string[]; exclude: string[]; include: string[]; max_creators?: number }
export type Pick = { creator: string; posts: number; cost: number; typical_views_per_post: number; usual_views: number; range_80: [number, number]; audit: string; to_check: string; wrong_if: string; confidence?: string }
export type Plan = { effects?: { agent: string; without: string; changed: { creator: string; with: number; without: number }[]; views: number | null }[]; total_range?: [number, number]; limit_cost?: number; budget: number; spent: number; unspent: number; unspent_reason: string; rough_total_views: number; as_of: string; solver: string; gave_up: { creator: string; typical_views: number; why: string }[]; picks: Pick[]; creators: Record<string, Info>; why_not: Record<string, string>; trends: Record<string, Trend>; agents: Agent[]; resolution: { agreed: string[]; stance: string; conflicts: Conflict[] } }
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

export const n = (x: number) => Math.round(x).toLocaleString('en-IN')
export type Info = { usual_views: number; typical_views: number; range_80: [number, number]; topic_fit: number; audit: string; to_check: string; uses_avoid: boolean }
export type Creator = Info & { creator: string; predicted_views: number; posts: number; why_not: string }
export const roster = (p: Plan): Creator[] => Object.entries(p.creators).map(([creator, c]) => ({
  ...c, creator, predicted_views: c.typical_views, posts: p.picks.find(x => x.creator === creator)?.posts ?? 0, why_not: p.why_not[creator] ?? '' }))
export type Agent = { agent: string; status: string; seconds: number; inputs: string[]; findings: string[]; evidence: string[]; uncertainty: string[]; warnings: string[]; limitations: string[] }
export type Conflict = { creator: string; for: string; against: { agent: string; says: string; rule: string; would_change?: string }[]; posts: number; posts_without_flags: number }
export type SortKey = 'predicted_views' | 'usual_views' | 'topic_fit'
export const rank = (list: Creator[], by: SortKey, query: string) =>
  list.filter(c => c.creator.toLowerCase().includes(query.trim().toLowerCase())).sort((a, b) => b[by] - a[by])
export type Trend = { now: number; forecast: number; range: [number, number]; beats_no_change: boolean; posts: number; held_out_windows: number; held_out_mae: { chosen: number; no_change: number }; history: number[] }
export type Evaluation = { chosen: string; rows: Record<string, number>; test_mae_log: Record<string, number>; test_rmse_log: number; test_r2: number; coverage_of_80_range: number; calibration?: Record<string, { group: string; n: number; predicted: number; actual: number; coverage: number }[]>; residuals?: { counts: number[]; edges: number[] }; abstention?: { active: boolean; share_of_test: number; mae_abstained: number | null; mae_kept: number | null }; by_format: Record<string, { n: number; model_mae: number; median_mae: number; coverage: number }> }
export type Evidence = { demo: boolean; data: Record<string, unknown> | null; model: Evaluation | null; plan_test: unknown; language_model: unknown }
export const pct = (x: number) => `${(100 * x).toFixed(1)}%`
export const flagged = (c: Creator) => c.audit !== 'no unusual pattern' || c.uses_avoid || c.topic_fit < 0.1
export type Version = { state: State; plan: Plan }
export function save(name: string, data: unknown) {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }))
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}
export type Scenario = { label: string; budget: number; spent: number; posts: number; creators: string[]; typical_views: number; low_views: number }
export type Scenarios = { budgets: Scenario[]; alternatives: Scenario[] }
