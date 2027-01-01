import type { Plan } from './api'

export function toCsv(p: Plan, demo: boolean) {
  const rows = [['creator', 'posts', 'simulated_cost_inr', 'typical_views_per_post', 'low', 'high', 'audit'],
    ...p.picks.map(x => [x.creator, x.posts, x.cost, x.typical_views_per_post, ...x.range_80, x.audit])]
  return [`# Simulated prices. Retrospective results.${demo ? ' SYNTHETIC DEMO DATA.' : ''}`, ...rows.map(r => r.join(','))].join('\n')
}

export function download(name: string, text: string) {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([text], { type: 'text/csv' }))
  a.download = name
  a.click()
  URL.revokeObjectURL(a.href)
}
