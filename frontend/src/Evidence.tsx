import { useEffect, useState } from 'react'
import { api, Evidence, n, pct } from './api'

export default function EvidenceScreen() {
  const [e, setEvidence] = useState<Evidence>()
  const [error, setError] = useState('')
  useEffect(() => { api<Evidence>('/api/evidence').then(setEvidence).catch(x => setError(x.message)) }, [])
  if (!e) return <p role="status">{error || 'Loading evidence…'}</p>

  const download = () => {
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([JSON.stringify(e, null, 2)], { type: 'application/json' }))
    a.download = `mitvyantra-evidence${e.demo ? '-synthetic' : ''}.json`
    a.click()
    setTimeout(() => URL.revokeObjectURL(a.href), 1000)
  }
  const m = e.model
  return <>
    <h1>Evidence</h1>
    <button onClick={download}>Download evidence (JSON)</button>
    <h2>Model</h2>
    {!m ? <p>No evaluation file. Run python -m ml.train.</p> : <>
      <p className="warn">Retrospective results: view counts were recorded at crawl time, not at the original prediction date.</p>
      <p>Chosen model: {m.chosen}. Test rows: {n(m.rows.test)}. Errors are on log views, so lower is better.</p>
      <p>Error (MAE) {m.test_mae_log.model.toFixed(3)}; recent average {m.test_mae_log.recent_average.toFixed(3)}; recent median {m.test_mae_log.recent_median.toFixed(3)}. RMSE {m.test_rmse_log.toFixed(3)}, R² {m.test_r2.toFixed(3)}. The 80% range covered {pct(m.coverage_of_80_range)}.</p>
      <div className="scroll"><table><thead><tr><th>Format</th><th>Posts</th><th>Model error</th><th>Median baseline</th><th>Coverage</th></tr></thead>
        <tbody>{Object.entries(m.by_format).map(([name, f]) => <tr key={name}><td>{name}</td><td>{n(f.n)}</td>
          <td className={f.model_mae >= f.median_mae ? 'warn' : ''}>{f.model_mae.toFixed(3)}{f.model_mae >= f.median_mae && ' (no better)'}</td>
          <td>{f.median_mae.toFixed(3)}</td><td>{pct(f.coverage)}</td></tr>)}</tbody></table></div>
    </>}
    <h2>Data quality and provenance</h2>
    {!e.data ? <p>No data-quality report. The synthetic demo does not write one.</p> : <div className="scroll"><table>
      <tbody>{Object.entries(e.data).map(([k, v]) => <tr key={k}><th>{k.replaceAll('_', ' ')}</th><td>{typeof v === 'object' ? JSON.stringify(v) : String(v)}</td></tr>)}</tbody></table></div>}
    {[['Plan test', e.plan_test], ['Language-model baseline', e.language_model]].map(([title, value]) => value ?
      <details key={title as string}><summary>{title as string}</summary><pre>{JSON.stringify(value, null, 2)}</pre></details> : null)}
  </>
}
