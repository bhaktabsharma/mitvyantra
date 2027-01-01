import { Fragment, useEffect, useState } from 'react'
import { api, Health, n, Plan, problem, save, State, terms, Version } from './api'
import { compare, isUndo } from './compare'
import { download, toCsv } from './export'
import Reasoning from './Reasoning'
import Stats from './Visuals'
import Scenarios from './Scenarios'

const key = (s: State) => JSON.stringify([s.budget, s.brand, s.avoid, s.exclude, s.include, s.max_creators ?? 10])
const EXAMPLES = ['We want college students to notice our new sunscreen, budget ₹10 lakh.', 'Launch a haircare range with ₹10 lakh, avoid giveaway.', 'Skincare for college students with ₹6,00,000, max 6 creators.']
const CHECK: Record<string, string> = { check: 'Check needed', 'not enough data': 'Little data' }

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
  const [tab, setTab] = useState<'chat' | 'plan'>('chat')
  const [confirming, setConfirming] = useState('')
  const [approved, setApproved] = useState<{ key: string; at: string }>()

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
    setPlan(j.plan); setApproved({ key: key(built!), at: new Date().toLocaleString('en-IN') }); setMessage(j.saved ? `Approved and saved as ${j.file}.` : 'Approved. Download the plan to keep it.')
  })
  const remove = (id: string) => { const next = [...exclude, id], kept = include.filter(x => x !== id); setExclude(next); setInclude(kept); build({ ...state, exclude: next, include: kept }) }
  const stale = !built || key(built) !== key(state)

  const picks = plan?.picks ?? []
  const posts = picks.reduce((sum, p) => sum + p.posts, 0)
  const checks = picks.filter(p => p.audit !== 'no unusual pattern')
  const locked = !!built && approved?.key === key(built)
  const demo = health?.demo ? '-synthetic' : ''
  const chip = (text: string) => { setGoal(text); setTab('chat') }
  const drop = (t: string) => { const next = terms(avoid).filter(x => x !== t); setAvoid(next.join(', ')); build({ ...state, avoid: next }) }
  const open = (id: string) => { setFocus(id); document.getElementById(id)?.scrollIntoView({ block: 'center' }) }
  const keywords = topics.filter(t => !health?.topics.includes(t))
  const composer = <>
    <label>{built ? 'Ask for a change, or ask why' : 'Your goal and total budget'}<textarea rows={plan || log.length ? 3 : 2} maxLength={500} value={goal} onChange={e => setGoal(e.target.value)} /></label>
    <button disabled={busy || !goal.trim()} onClick={() => send(goal)}>{busy ? 'Working…' : 'Send'}</button>
    {past.length > 0 && <button className="quiet" disabled={busy} onClick={undo}>Undo</button>}
    <p role="status">{message}</p>
  </>

  if (!plan && !log.length) return <main className="start"><section>
    <span className="badge">Creator spend co-pilot</span>
    <h1 className="hero">One sentence in. A creator plan you can defend.</h1>
    <p className="mute">Say your goal and budget. Question any pick, change it, then approve.</p>
    <div className="glass composer">{composer}</div>
    <div className="examples">{EXAMPLES.map((x, i) => <button className="quiet" key={x} onClick={() => setGoal(x)}><b>{['Student launch', 'Haircare range', 'Tighter budget'][i]}</b>{x}</button>)}</div>
    <ol className="steps">{[['Predict', 'Views estimated from past posts'], ['Allocate', 'Budget solved within visible limits'], ['Explain', 'Each pick says what would prove it wrong']].map(([title, text]) => <li className="glass" key={title}><b>{title}</b>{text}</li>)}</ol>
  </section></main>

  return <>
    <div className="tabs">{(['chat', 'plan'] as const).map(t => <button key={t} className={tab === t ? '' : 'quiet'} aria-pressed={tab === t} onClick={() => setTab(t)}>{t === 'chat' ? 'Conversation' : 'Plan'}</button>)}</div>
    <main>
      <section className={tab === 'chat' ? 'glass' : 'glass off'}>
        <ul className="log" aria-live="polite">{log.map((l, i) => <li key={i}><b>You:</b> {l.you}<br />{l.reply}</li>)}</ul>
        {!built && !budget && ['₹5,00,000', '₹10,00,000'].map(x => <button className="quiet" key={x} disabled={busy} onClick={() => send(`budget ${x}`)}>{x}</button>)}
        {composer}
      </section>
      <section className={tab === 'plan' ? '' : 'off'}>
        {!plan ? <p className="mute">No plan yet. Reply in the conversation.</p> : <>
          {stale && <p className="warn">This plan is out of date. <button onClick={() => build(state)}>Rebuild</button></p>}
          <h2>{picks.length ? `Fund ${picks.length} creators with ${posts} posts for ₹${n(plan.spent)} of ₹${n(plan.budget)}.` : `No creator could be funded: ${plan.unspent_reason}.`}</h2>
          <p>About <b>{n(plan.rough_total_views)}</b> views{plan.total_range && `, or ${n(plan.total_range[0])} to ${n(plan.total_range[1])} if every post runs low or high together (not backtested)`}.</p>
          <Stats plan={plan} />
          <div className="chips">
            {built && <button className="quiet" onClick={() => chip(`Change the budget to ₹${n(built.budget ?? 0)}`)}>Budget ₹{n(built.budget ?? 0)}</button>}
            {built?.brand.filter(t => health?.topics.includes(t)).map(t => <button className="quiet" key={t} onClick={() => chip(`Do not include ${t}`)}>{t}</button>)}
            <button className="quiet" onClick={() => chip(`Max ${limit} creators`)}>Up to {limit} creators</button>
            {built?.avoid.map(t => <button className="quiet" key={t} aria-label={`Stop avoiding ${t}`} onClick={() => drop(t)}>Avoiding {t} ✕</button>)}
            {keywords.length > 0 && <button className="quiet" onClick={() => setTopics(topics.filter(t => !keywords.includes(t)))}>Keywords {keywords.join(', ')} ✕</button>}
            {include.length > 0 && <button className="quiet" onClick={() => setInclude([])}>Forced {include.join(', ')} ✕</button>}
            {exclude.length > 0 && <button className="quiet" onClick={() => setExclude([])}>Removed {exclude.join(', ')} ✕</button>}
          </div>
          <div className="bar">{picks.map(p => <button key={p.creator} aria-label={`Creator ${p.creator}, ₹${n(p.cost)}`} title={`Creator ${p.creator}: ₹${n(p.cost)}`} style={{ width: `${100 * p.cost / plan.budget}%` }} onClick={() => open(p.creator)} />)}</div>
          <p className="mute">₹{n(plan.unspent)} unspent{plan.unspent_reason && `: ${plan.unspent_reason}`}. Prices are simulated. Planned as of {plan.as_of}.{!!plan.limit_cost && ` The creator limit changes views by ${n(-plan.limit_cost)}.`}</p>
          {plan.solver !== 'optimal' && <p className="warn">The solver hit its time limit, so this may not be the best plan.</p>}
          <div className="scroll"><table className="picks"><thead><tr><th>Creator</th><th>Posts</th><th>Cost</th><th>Typical views</th><th>Confidence</th><th>Check</th></tr></thead>
            <tbody>{picks.map(p => <Fragment key={p.creator}>
              <tr id={p.creator} className={focus === p.creator ? 'on' : ''}>
                <th scope="row"><button className="quiet" aria-expanded={focus === p.creator} onClick={() => setFocus(focus === p.creator ? '' : p.creator)}>Creator {p.creator}</button></th>
                <td data-label="Posts">{p.posts}</td><td data-label="Cost">₹{n(p.cost)}</td><td data-label="Typical views">{n(p.typical_views_per_post)}</td><td data-label="Confidence">{p.confidence}</td>
                <td data-label="Check">{CHECK[p.audit] ? <span className="warn">{CHECK[p.audit]}</span> : 'None found'}</td></tr>
              {focus === p.creator && <tr><td className="why" colSpan={6}>Likely range {n(p.range_80[0])} to {n(p.range_80[1])} views per post (meant to hold 8 posts in 10); usual {n(p.usual_views)}. {p.to_check && `To check: ${p.to_check}. `}Wrong if {p.wrong_if}.<br />
                <button className="quiet" disabled={busy} onClick={() => { send(`why ${p.creator}`); setTab('chat') }}>Why this creator?</button>
                <button className="quiet" disabled={busy} onClick={() => remove(p.creator)}>Remove and rebuild</button></td></tr>}
            </Fragment>)}</tbody></table></div>
          {built && confirming === key(built) ? <div className="glass">
            <p>Approve ₹{n(plan.spent)} for {picks.length} creators and {posts} posts, about {n(plan.rough_total_views)} views? {checks.length ? `Open checks: ${checks.map(p => p.creator).join(', ')}.` : 'No checks open.'} Prices are simulated.</p>
            <button disabled={busy || stale} onClick={() => { setConfirming(''); approve() }}>Confirm approval</button><button className="quiet" onClick={() => setConfirming('')}>Cancel</button>
          </div> : <div className="approve">
            <button disabled={busy || stale || locked || !picks.length} onClick={() => setConfirming(key(built!))}>{locked ? `Approved ${approved!.at}` : 'Approve plan'}</button>
            <button className="quiet" disabled={stale} onClick={() => save(`mitvyantra-plan${demo}.json`, plan)} aria-label="Download JSON">JSON ↓</button>
            <button className="quiet" disabled={stale} onClick={() => download(`mitvyantra-plan${demo}.csv`, toCsv(plan, !!health?.demo))} aria-label="Download CSV">CSV ↓</button>
          </div>}
          {built && <Scenarios key={key(built)} state={built} disabled={busy || stale} onUse={b => { setBudget(String(b)); build({ ...state, budget: b }) }} />}
          <Reasoning plan={plan} />
          {plan.gave_up.length > 0 && <h3>Left out</h3>}
          {plan.gave_up.map(g => <p className="mute" key={g.creator}>Creator {g.creator}: {n(g.typical_views)} typical views, {g.why}. <button className="quiet" disabled={busy} onClick={() => { send(`why not ${g.creator}`); setTab('chat') }}>Why not?</button></p>)}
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
