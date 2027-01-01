import { flagged, n, pct, Plan, roster, Trend } from './api'

function Spark({ t }: { t: Trend }) {
  const max = Math.max(...t.history, t.range[1], 0.01)
  const y = (v: number) => 58 - 54 * v / max
  const x = (t.history.length - 1) * 8 + 24
  return <svg viewBox="0 0 240 62" role="img" aria-label={`Weekly share for ${t.history.length} weeks, then forecast ${pct(t.forecast)}`}>
    <polyline points={t.history.map((v, i) => `${i * 8},${y(v)}`).join(' ')} fill="none" stroke="var(--violet)" strokeWidth="2" />
    <line x1={x} x2={x} y1={y(t.range[0])} y2={y(t.range[1])} stroke="var(--cyan)" strokeWidth="4" />
    <circle cx={x} cy={y(t.forecast)} r="3.5" fill="var(--ink)" />
  </svg>
}

export default function TrendsAudit({ plan }: { plan: Plan }) {
  const trends = Object.entries(plan.trends)
  const rows = roster(plan).filter(flagged)
  return <>
    <h1>Trends</h1>
    <p className="mute">Each topic’s share of posts, not audience demand. The dot is the four-week forecast and the bar its range.</p>
    {trends.length === 0 && <p>Not enough history to forecast.</p>}
    <div className="trio trends">{trends.map(([topic, t]) => t.posts === 0 ? <article className="glass" key={topic}><h3>{topic}</h3><p className="mute">No posts on this topic, so there is nothing to forecast.</p></article> : <article className="glass" key={topic}>
      <h3>{topic}</h3><Spark t={t} />
      <p>Now {pct(t.now)}, forecast {pct(t.forecast)} (range {pct(t.range[0])} to {pct(t.range[1])}).</p>
      <p className={t.beats_no_change ? 'mute' : 'warn'}>{t.beats_no_change ? 'Trend used: it beat “no change” in earlier windows.' : 'No trend used: it did not beat “no change” in earlier windows.'}</p>
      <p className="mute">Held-out error {t.held_out_mae.chosen.toFixed(3)}, no change {t.held_out_mae.no_change.toFixed(3)}; {t.held_out_windows} overlapping windows, {n(t.posts)} posts.</p>
    </article>)}</div>
    <h2>Campaign audit</h2>
    <p className="mute">Reads titles and tags only. An unusual pattern is a prompt to check, not proof of fraud.</p>
    {rows.length === 0 ? <p>No creator was flagged, off topic or using an avoid term.</p> : <div className="scroll"><table>
      <thead><tr><th>Creator</th><th>Audit</th><th>Detail</th><th>Avoid term</th><th>Topic fit</th><th>Posts</th></tr></thead>
      <tbody>{rows.slice(0, 50).map(c => <tr key={c.creator}><td>{c.creator}</td><td>{c.audit}</td><td>{c.to_check || '–'}</td>
        <td className={c.uses_avoid ? 'warn' : ''}>{c.uses_avoid ? 'yes' : 'no'}</td><td>{n(100 * c.topic_fit)}%</td><td>{c.posts}</td></tr>)}</tbody>
    </table></div>}
    {rows.length > 50 && <p className="mute">Showing 50 of {rows.length}.</p>}
  </>
}
