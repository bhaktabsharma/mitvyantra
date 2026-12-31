import { useState } from 'react'
import { api, n, Scenarios as Result, State } from './api'

export default function Scenarios({ state, disabled, onUse }: { state: State; disabled: boolean; onUse: (budget: number) => void }) {
  const [result, setResult] = useState<Result>()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function load() {
    setBusy(true); setError('')
    try { setResult(await api<Result>('/api/scenarios', state)) } catch (e) { setError((e as Error).message) }
    setBusy(false)
  }
  const base = result?.alternatives[0]
  const top = Math.max(1, ...(result?.budgets.map(r => r.typical_views) ?? []))

  return <>
    <h3>Budget and alternatives</h3>
    <button className="quiet" disabled={disabled || busy} onClick={load}>{busy ? 'Solving…' : 'Compare scenarios'}</button>
    {error && <p className="warn">{error}</p>}
    {result && base && <>
      <div className="scroll"><table><thead><tr><th>Budget</th><th>Spent</th><th>Posts</th><th>Typical views</th><th>Use</th></tr></thead>
        <tbody>{result.budgets.map(r => <tr key={r.label}><td>₹{n(r.budget)}</td><td>₹{n(r.spent)}</td><td>{r.posts}</td>
          <td>{n(r.typical_views)}<span className="meter" style={{ width: `${80 * r.typical_views / top}px` }} /></td>
          <td>{r.label === '100%' ? 'current' : <button className="quiet" disabled={disabled} onClick={() => onUse(r.budget)}>Plan this</button>}</td></tr>)}</tbody></table></div>
      <div className="scroll"><table><thead><tr><th>At ₹{n(base.budget)}</th><th>Creators</th><th>Typical views</th><th>Sum of low estimates</th><th>Added / dropped</th></tr></thead>
        <tbody>{result.alternatives.map(r => <tr key={r.label}><td>{r.label}</td><td>{r.creators.length}</td><td>{n(r.typical_views)}</td><td>{n(r.low_views)}</td>
          <td>+{r.creators.filter(c => !base.creators.includes(c)).length} / −{base.creators.filter(c => !r.creators.includes(c)).length}</td></tr>)}</tbody></table></div>
      <p className="mute">Rough totals of per-post estimates, not guarantees or probability bounds. No alternative relaxes a constraint.</p>
    </>}
  </>
}
