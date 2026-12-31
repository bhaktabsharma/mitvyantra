import { Plan } from './api'

const PARTS = ['inputs', 'findings', 'evidence', 'uncertainty', 'warnings', 'limitations'] as const

export default function Agents({ plan }: { plan: Plan }) {
  const { agreed, conflicts, stance } = plan.resolution
  return <>
    <h1>Agent reasoning</h1>
    <div className="trio">{plan.agents.map(a => <article className="glass" key={a.agent}>
      <h3>{a.agent}</h3><p className={a.status === 'ok' ? 'mute' : 'warn'}>{a.status}, {a.seconds}s</p>
      {PARTS.map(k => a[k].length > 0 && <details key={k} open={k === 'warnings'}><summary>{k} ({a[k].length})</summary><ul>{a[k].map((x, i) => <li key={i}>{x}</li>)}</ul></details>)}
    </article>)}</div>
    <p className="mute">↓ Their evidence goes to the budget optimiser, a mathematical solver and not a language model.</p>
    <section className="glass"><h2>Decision</h2><p>{stance}</p>
      <p className="mute">Funded with no objection: {agreed.join(', ') || 'none'}.</p>
      {conflicts.length === 0 && <p>No disagreements among the five highest predictions.</p>}
      {conflicts.map(x => <article key={x.creator}><h3>{x.creator}</h3><p>{x.for}</p>
        {x.against.map(o => <p className="warn" key={o.agent}>{o.agent}: {o.says}. {o.rule}</p>)}
        <p className="mute">Posts in plan: {x.posts}. Without audit flags: {x.posts_without_flags}.</p></article>)}
    </section>
  </>
}
