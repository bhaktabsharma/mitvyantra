import { useEffect, useState } from 'react'
import { api, Health, Plan, problem, State, terms } from './api'

const n = (x: number) => Math.round(x).toLocaleString('en-IN')
const key = (s: State) => JSON.stringify([s.budget, s.brand, s.avoid, s.exclude])
const EXAMPLES = ['We want college students to notice our new sunscreen.', 'Launch a haircare range with ₹10 lakh, avoid giveaway.']

export default function PlanScreen() {
  const [health, setHealth] = useState<Health>()
  const [goal, setGoal] = useState('')
  const [topics, setTopics] = useState<string[]>([])
  const [budget, setBudget] = useState('')
  const [avoid, setAvoid] = useState('')
  const [exclude, setExclude] = useState<string[]>([])
  const [plan, setPlan] = useState<Plan>()
  const [built, setBuilt] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => { api<Health>('/api/health').then(setHealth).catch(e => setMessage(e.message)) }, [])
  const state: State = { budget: Number(budget) || null, brand: topics, avoid: terms(avoid), exclude }

  async function run(work: () => Promise<void>) {
    setBusy(true); setMessage('')
    try { await work() } catch (e) { setMessage((e as Error).message) }
    setBusy(false)
  }
  function build(s: State) {
    const bad = problem(s)
    if (bad) return setMessage(bad)
    run(async () => { setPlan(await api<Plan>('/api/plan', s)); setBuilt(key(s)) })
  }
  const readGoal = () => run(async () => {
    const j = await api<{ reply: string; state: State; plan: Plan | null }>('/api/chat', { message: goal, state })
    setTopics(j.state.brand); setBudget(String(j.state.budget ?? '')); setAvoid(j.state.avoid.join(', ')); setExclude(j.state.exclude)
    setMessage(j.reply)
    if (j.plan) { setPlan(j.plan); setBuilt(key(j.state)) }
  })
  const remove = (id: string) => { const next = [...exclude, id]; setExclude(next); build({ ...state, exclude: next }) }

  return <>
    <header><strong>Mitvyantra AI</strong><a href="/">Classic view: chat, agents and evidence</a></header>
    {health?.demo && <p className="warn">Synthetic demo data. These are not real creators or results.</p>}
    {health && !health.model_ready && <p className="warn">No usable model. Run ingest and train first.</p>}
    <main>
      <section className="glass">
        <h1>Plan a campaign</h1>
        <label>Describe your goal<textarea rows={3} maxLength={500} value={goal} onChange={e => setGoal(e.target.value)} /></label>
        {EXAMPLES.map(x => <button className="quiet" key={x} onClick={() => setGoal(x)}>{x}</button>)}
        <button disabled={busy || !goal.trim()} onClick={readGoal}>Fill in from my goal</button>
        <fieldset><legend>Topics</legend>{health?.topics.map(t => <label className="topic" key={t}>
          <input type="checkbox" checked={topics.includes(t)} onChange={() => setTopics(topics.includes(t) ? topics.filter(x => x !== t) : [...topics, t])} />{t}</label>)}</fieldset>
        <label>Budget (₹)<input inputMode="numeric" value={budget} onChange={e => setBudget(e.target.value.replace(/\D/g, ''))} /></label>
        <label>Avoid terms, separated by commas<input value={avoid} onChange={e => setAvoid(e.target.value)} /></label>
        <button disabled={busy} onClick={() => build(state)}>{busy ? 'Working…' : 'Build plan'}</button>
        {exclude.length > 0 && <button className="quiet" onClick={() => setExclude([])}>Restore removed: {exclude.join(', ')}</button>}
        <p role="status">{message}</p>
      </section>
      <section>
        {!plan ? <p className="mute">Choose topics and a budget, then build a plan.</p> : <>
          {built !== key(state) && <p className="warn">Settings changed. Build the plan again.</p>}
          <h2>₹{n(plan.spent)} of ₹{n(plan.budget)} allocated</h2>
          <div className="bar">{plan.picks.map(p => <i key={p.creator} title={`${p.creator}: ₹${n(p.cost)}`} style={{ width: `${100 * p.cost / plan.budget}%` }} />)}</div>
          <p className="mute">₹{n(plan.unspent)} unspent. About {n(plan.rough_total_views)} views, a rough total and not a guarantee. Planned as of {plan.as_of}; prices are simulated.</p>
          {plan.solver !== 'optimal' && <p className="warn">The solver hit its time limit, so this may not be the best plan.</p>}
          {plan.picks.map(p => <article className="glass" key={p.creator}>
            <h3>{p.creator}: {p.posts} post(s), ₹{n(p.cost)}</h3>
            <p>Typical {n(p.typical_views_per_post)} views per post (80% range {n(p.range_80[0])} to {n(p.range_80[1])}); usual {n(p.usual_views)}.</p>
            <p className={p.audit === 'check' ? 'warn' : 'mute'}>Audit: {p.audit}{p.to_check && ` (${p.to_check})`}</p>
            <button className="quiet" disabled={busy} onClick={() => remove(p.creator)}>Remove and rebuild</button>
          </article>)}
        </>}
        <p className="mute">{health?.notice}</p>
      </section>
    </main>
  </>
}
