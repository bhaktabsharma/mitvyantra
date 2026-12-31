import { useState } from 'react'
import { Creator, n, rank, SortKey } from './api'

export default function Creators({ creators }: { creators: Creator[] }) {
  const [query, setQuery] = useState('')
  const [by, setBy] = useState<SortKey>('predicted_views')
  const [picked, setPicked] = useState<string[]>([])
  const rows = rank(creators, by, query)
  const max = Math.log1p(Math.max(1, ...creators.map(c => c.range_80[1])))
  const at = (x: number) => 100 * Math.log1p(x) / max
  const toggle = (id: string) => setPicked(picked.includes(id) ? picked.filter(x => x !== id) : [...picked, id].slice(-3))

  return <>
    <h1>Creators</h1>
    <label>Search by ID<input value={query} onChange={e => setQuery(e.target.value)} /></label>
    <label>Sort by <select value={by} onChange={e => setBy(e.target.value as SortKey)}>
      <option value="predicted_views">Predicted views</option><option value="usual_views">Usual views</option><option value="topic_fit">Topic fit</option></select></label>
    <p className="mute">Tick up to three to compare. Bars show the 80% prediction range on a log scale.</p>
    <div className="trio">{creators.filter(c => picked.includes(c.creator)).map(c => <article className="glass" key={c.creator}>
      <h3>{c.creator}</h3>
      <p>Predicted {n(c.predicted_views)} views (range {n(c.range_80[0])} to {n(c.range_80[1])}). Usual {n(c.usual_views)}.</p>
      <p>Topic fit {n(100 * c.topic_fit)}%. Audit: {c.audit}{c.to_check && ` (${c.to_check})`}.</p>
      <p>{c.posts ? `In the plan: ${c.posts} post(s).` : `Not funded: ${c.why_not}`}</p>
    </article>)}</div>
    <div className="scroll"><table>
      <thead><tr><th>Compare</th><th>Creator</th><th>Predicted</th><th>80% range</th><th>Topic fit</th><th>Audit</th><th>Posts</th></tr></thead>
      <tbody>{rows.slice(0, 50).map(c => <tr key={c.creator}>
        <td><input type="checkbox" aria-label={`Compare ${c.creator}`} checked={picked.includes(c.creator)} onChange={() => toggle(c.creator)} /></td>
        <td>{c.creator}</td><td>{n(c.predicted_views)}</td>
        <td><span className="range" role="img" aria-label={`${n(c.range_80[0])} to ${n(c.range_80[1])}`} title={`${n(c.range_80[0])} to ${n(c.range_80[1])}`}>
          <i style={{ left: `${at(c.range_80[0])}%`, width: `${at(c.range_80[1]) - at(c.range_80[0])}%` }} /><b style={{ left: `${at(c.predicted_views)}%` }} /></span></td>
        <td>{n(100 * c.topic_fit)}%</td><td className={c.audit === 'check' ? 'warn' : ''}>{c.audit}</td><td>{c.posts}</td>
      </tr>)}</tbody>
    </table></div>
    <p className="mute">Showing {Math.min(50, rows.length)} of {rows.length}.</p>
  </>
}
