import { useEffect, useState } from 'react'
import Agents from './Agents'
import { api, Health, Plan, roster } from './api'
import Creators from './Creators'
import EvidenceScreen from './Evidence'
import TrendsAudit from './TrendsAudit'
import PlanScreen from './Plan'

const VIEWS: Record<string, string> = { plan: 'Plan', creators: 'Creators', trends: 'Trends and audit', agents: 'Agent reasoning', evidence: 'Evidence' }

export default function App() {
  const [health, setHealth] = useState<Health>()
  const [plan, setPlan] = useState<Plan>()
  const [hash, setHash] = useState(location.hash)
  const [error, setError] = useState('')

  useEffect(() => {
    api<Health>('/api/health').then(setHealth).catch(e => setError(e.message))
    const change = () => setHash(location.hash)
    addEventListener('hashchange', change)
    return () => removeEventListener('hashchange', change)
  }, [])
  const view = VIEWS[hash.slice(1)] ? hash.slice(1) : 'plan'

  return <>
    <header><strong>Mitvyantra AI</strong><nav>
      {Object.entries(VIEWS).map(([id, label]) => <a key={id} href={`#${id}`} aria-current={view === id ? 'page' : undefined}>{label}</a>)}
      <a href="/classic">Classic view</a></nav></header>
    {error && <p className="warn">{error}</p>}
    {health?.demo && <p className="warn">Synthetic demo data. These are not real creators or results.</p>}
    {health && !health.model_ready && <p className="warn">No usable model. Run ingest and train first.</p>}
    <div hidden={view !== 'plan'}><PlanScreen health={health} onPlan={setPlan} /></div>
    {view === 'evidence' && <div className="page"><EvidenceScreen /></div>}
    {view !== 'plan' && view !== 'evidence' && <div className="page">
      {!plan ? <p>Build a plan on the <a href="#plan">Plan screen</a> first.</p> : view === 'creators' ? <Creators creators={roster(plan)} />
        : view === 'trends' ? <TrendsAudit plan={plan} /> : <Agents plan={plan} />}
    </div>}
  </>
}
