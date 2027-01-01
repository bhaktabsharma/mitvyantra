import { useEffect, useState } from 'react'
import { n, Plan } from './api'

const COLORS = ['#7C5CFF', '#22D3EE', '#34D399', '#FBBF24', '#F472B6', '#60A5FA']

function Count({ to }: { to: number }) {
  const [value, setValue] = useState(0)
  useEffect(() => {
    let frame = 0
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches, start = performance.now()
    const step = (time: number) => {
      const k = still ? 1 : Math.min(1, Math.max(0, (time - start) / 700))
      setValue(to * (1 - (1 - k) ** 3))
      if (k < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
    return () => cancelAnimationFrame(frame)
  }, [to])
  return <>{n(value)}</>
}

export default function Stats({ plan }: { plan: Plan }) {
  let used = 0
  const ring = plan.picks.map((p, i) => {
    const from = used
    used += 100 * p.cost / plan.budget
    return `${COLORS[i % COLORS.length]} ${from}% ${used}%`
  })
  const cards: [string, number][] = [
    ['Rough total views', plan.rough_total_views], ['Creators', plan.picks.length],
    ['Posts', plan.picks.reduce((sum, p) => sum + p.posts, 0)],
    ['Checks open', plan.picks.filter(p => p.audit !== 'no unusual pattern').length]]
  return <div className="stats">
    <div className="donut" role="img" aria-label={`${Math.round(used)}% of budget allocated`} style={{ background: `conic-gradient(${[...ring, `var(--line) ${used}% 100%`].join(',')})` }}>
      <span><b>{Math.round(used)}%</b>of budget</span></div>
    {cards.map(([label, value]) => <div className="glass stat" key={label}><small>{label}</small><b><Count to={value} /></b></div>)}
  </div>
}
