import { useEffect, useState } from 'react'
import { api, Health, n, Plan, problem, save, State, terms, Version } from './api'
import { compare, isUndo } from './compare'
import Scenarios from './Scenarios'

const key = (s: State) => JSON.stringify([s.budget, s.brand, s.avoid, s.exclude, s.include, s.max_creators ?? 10])
const EXAMPLES = ['We want college students to notice our new sunscreen.', 'Launch a haircare range with ₹10 lakh, avoid giveaway.']

export default function PlanScreen({ health, onPlan }: { health?: Health; onPlan: (p?: Plan) => void }) {
  const [goal, setGoal] = useState('')
  const [topics, setTopics] = useState<string[]>([])
  const [budget, setBudget] = useState('')
  const [avoid, setAvoid] = useState('')
  const [exclude, setExclude] = useState<string[]>([])
  const [include, setInclude] = useState<string[]>([])
  const [limit, setLimit] = useState(10)
  const [focus, setFocus] = useState('')
  const [plan, setPlan] = useState<Plan>()
  const [built, setBuilt] = useState<State>()
  const [log, setLog] = useState<{ you: string; reply: string }[]>([])
  const [past, setPast] = useState<Version[]>([])
  const [cmp, setCmp] = useState<number>()
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => { onPlan(plan) }, [plan, onPlan])
  const state: State = { budget: Number(budget) || null, brand: topics, avoid: terms(avoid), exclude, include, max_creators: limit }

  async function run(work: () => Promise<void>) {
    setBusy(true); setMessage('')
    try { await work() } catch (e) { setMessage((e as Error).message) }
    setBusy(false)
  }
  function build(s: State) {
    const bad = problem(s)
    if (bad) return setMessage(bad)
    run(async () => show(await api<Plan>('/api/plan', s), s))
  }
  function show(next: Plan, s: State) {
    if (plan && built && key(built) !== key(s)) setPast(p => [...p, { state: built, plan }].slice(-10))
    setPlan(next); setBuilt(s); setCmp(undefined)
  }
  function fill(s: State) { setTopics(s.brand); setBudget(String(s.budget ?? '')); setAvoid(s.avoid.join(', ')); setExclude(s.exclude); setInclude(s.include); setLimit(s.max_creators ?? 10) }
  function undo() {
    const last = past[past.length - 1]
    if (!last) return setMessage('There is nothing to undo.')
    setPast(past.slice(0, -1)); setPlan(last.plan); setBuilt(last.state); fill(last.state)
    setCmp(undefined); setGoal(''); setMessage('Went back one version.')
  }
  const send = (text: string) => isUndo(text) ? undo() : run(async () => {
    const j = await api<{ reply: string; state: State; plan: Plan | null; clear?: boolean }>('/api/chat', { message: text, state })
    fill(j.state); setGoal(''); setLog(l => [...l, { you: text, reply: j.reply }].slice(-20))
    if (j.clear) {
      if (plan && built) setPast(p => [...p, { state: built, plan }].slice(-10))
      setPlan(undefined); setBuilt(undefined); setCmp(undefined)
    }
    if (j.plan) show(j.plan, j.state)
  })
  const approve = () => run(async () => {
    const j = await api<{ saved: boolean; file: string; plan: Plan }>('/api/approve', built)
    setPlan(j.plan); setMessage(j.saved ? `Approved and saved as ${j.file}.` : 'Approved. Download the plan to keep it.')
  })
  const remove = (id: string) => { const next = [...exclude, id], kept = include.filter(x => x !== id); setExclude(next); setInclude(kept); build({ ...state, exclude: next, include: kept }) }
  const stale = !built || key(built) !== key(state)

  return <>
    <main>
      <section className="glass">
        <h1>Plan a campaign</h1>
        <label>Describe your goal or ask for a change<textarea rows={3} maxLength={500} value={goal} onChange={e => setGoal(e.target.value)} /></label>
        <div className="examples"><span className="mute">Try an example: </span>{EXAMPLES.map(x => <button className="quiet" key={x} onClick={() => setGoal(x)}>{x}</button>)}</div>
        <button disabled={busy || !goal.trim()} onClick={() => send(goal)}>Send</button>
        <button className="quiet" disabled={busy || !past.length} onClick={undo}>Undo</button>
        <ul aria-live="polite">{log.map((l, i) => <li key={i}><b>You:</b> {l.you}<br />{l.reply}</li>)}</ul>
        <fieldset><legend>Topics</legend>{health?.topics.map(t => <label className="topic" key={t}>
          <input type="checkbox" checked={topics.includes(t)} onChange={() => setTopics(topics.includes(t) ? topics.filter(x => x !== t) : [...topics, t])} />{t}</label>)}</fieldset>
        <label>Budget (₹)<input inputMode="numeric" value={budget} onChange={e => setBudget(e.target.value.replace(/\D/g, ''))} /></label>
        <label>Avoid terms, separated by commas<input value={avoid} onChange={e => setAvoid(e.target.value)} /></label>
        <button disabled={busy} onClick={() => build(state)}>{busy ? 'Working…' : 'Build plan'}</button>
        {topics.some(t => !health?.topics.includes(t)) && <button className="quiet" onClick={() => setTopics(topics.filter(t => health?.topics.includes(t)))}>Remove keywords: {topics.filter(t => !health?.topics.includes(t)).join(', ')}</button>}
        {include.length > 0 && <button className="quiet" onClick={() => setInclude([])}>Stop forcing: {include.join(', ')}</button>}
        {exclude.length > 0 && <button className="quiet" onClick={() => setExclude([])}>Restore removed: {exclude.join(', ')}</button>}
        <p role="status">{message}</p>
      </section>
      <section>
        {!plan ? <p className="mute">Choose topics and a budget, then build a plan.</p> : <>
          {stale && <p className="warn">Settings changed. Build the plan again.</p>}
          <h2>₹{n(plan.spent)} of ₹{n(plan.budget)} allocated</h2>
          <div className="bar">{plan.picks.map(p => <i key={p.creator} role="button" tabIndex={0} aria-label={`Show ${p.creator}`} onClick={() => { setFocus(p.creator); document.getElementById(p.creator)?.scrollIntoView({ block: 'center' }) }} onKeyDown={e => e.key === 'Enter' && e.currentTarget.click()} title={`${p.creator}: ₹${n(p.cost)}`} style={{ width: `${100 * p.cost / plan.budget}%` }} />)}</div>
          <p className="mute">₹{n(plan.unspent)} unspent{plan.unspent_reason && `: ${plan.unspent_reason}`}. About {n(plan.rough_total_views)} views, a rough total and not a guarantee. Planned as of {plan.as_of}; prices are simulated.</p>
          {plan.total_range && <p className="mute">Total between {n(plan.total_range[0])} and {n(plan.total_range[1])} views if every post runs low or high together. This is wider than a true 80% range and is not backtested.</p>}
          {!!plan.limit_cost && <p className="mute">The creator limit changes rough views by {n(-plan.limit_cost)}.</p>}
          {!plan.picks.length && <p className="warn">No creator could be funded: {plan.unspent_reason}. Change the topics, budget or avoid terms.</p>}
          {plan.solver !== 'optimal' && <p className="warn">The solver hit its time limit, so this may not be the best plan.</p>}
          {plan.picks.map(p => <article className={focus === p.creator ? 'glass on' : 'glass'} id={p.creator} key={p.creator}>
            <h3>{p.creator}: {p.posts} post(s), ₹{n(p.cost)}{p.confidence && `, ${p.confidence} confidence`}</h3>
            <p>Typical {n(p.typical_views_per_post)} views per post (80% range {n(p.range_80[0])} to {n(p.range_80[1])}); usual {n(p.usual_views)}.</p>
            <p className={p.audit === 'check' ? 'warn' : 'mute'}>Audit: {p.audit}{p.to_check && ` (${p.to_check})`}</p>
            <p className="mute">This pick is wrong if {p.wrong_if}.</p>
            <button className="quiet" disabled={busy} onClick={() => send(`why ${p.creator}`)}>Why this creator?</button>
            <button className="quiet" disabled={busy} onClick={() => remove(p.creator)}>Remove and rebuild</button>
          </article>)}
          <button disabled={busy || stale || !plan.picks.length} onClick={approve}>Approve plan</button>
          <button className="quiet" disabled={stale} onClick={() => save(`mitvyantra-plan${health?.demo ? '-synthetic' : ''}.json`, plan)}>Download plan</button>
          {built && <Scenarios key={key(built)} state={built} disabled={busy || stale} onUse={b => { setBudget(String(b)); build({ ...state, budget: b }) }} />}
          {plan.gave_up.length > 0 && <h3>Left out</h3>}
          {plan.gave_up.map(g => <p className="mute" key={g.creator}>{g.creator}: {n(g.typical_views)} typical views, {g.why}. <button className="quiet" disabled={busy} onClick={() => send(`why not ${g.creator}`)}>Why not?</button></p>)}
          {past.length > 0 && <h3>Earlier versions</h3>}
          {past.map((v, i) => <p key={i}>Version {i + 1}: budget ₹{n(v.plan.budget)}, {v.plan.picks.length} creators, about {n(v.plan.rough_total_views)} views. <button className="quiet" disabled={busy} onClick={() => { show(v.plan, v.state); fill(v.state) }}>Restore</button> <button className="quiet" aria-expanded={cmp === i} onClick={() => setCmp(cmp === i ? undefined : i)}>{cmp === i ? 'Hide' : 'Compare'}</button></p>)}
          {cmp !== undefined && past[cmp] && <table><thead><tr><td /><th>Version {cmp + 1}</th><th>Current</th></tr></thead>
            <tbody>{compare(past[cmp].plan, plan).map(r => <tr key={r.label}><th scope="row">{r.label}</th><td>{r.then}</td><td>{r.now}</td></tr>)}</tbody></table>}
        </>}
        <p className="mute">{health?.notice}</p>
      </section>
    </main>
  </>
}
