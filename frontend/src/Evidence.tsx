import { useEffect, useState } from 'react'
import { api, Evidence, n, pct, save } from './api'

export default function EvidenceScreen() {
  const [e, setEvidence] = useState<Evidence>()
  const [error, setError] = useState('')
  useEffect(() => { api<Evidence>('/api/evidence').then(setEvidence).catch(x => setError(x.message)) }, [])
  if (!e) return <p role="status">{error || 'Loading evidence…'}</p>

  const download = () => save(`mitvyantra-evidence${e.demo ? '-synthetic' : ''}.json`, e)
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
      {Object.entries(m.calibration ?? {}).map(([title, rows]) => <div key={title}><h3>Calibration {title.replace('_', ' ')}</h3>
        <div className="scroll"><table><thead><tr><th>Group</th><th>Posts</th><th>Predicted × usual</th><th>Actual × usual</th><th>Coverage</th></tr></thead>
          <tbody>{rows.map(r => <tr key={r.group}><td>{r.group}</td><td>{n(r.n)}</td><td>{r.predicted.toFixed(2)}</td><td>{r.actual.toFixed(2)}</td>
            <td className={r.coverage < 0.75 ? 'warn' : ''}>{pct(r.coverage)}</td></tr>)}</tbody></table></div></div>)}
      {m.residuals && <><h3>Errors: actual minus predicted, log views</h3>
        <div className="hist">{m.residuals.counts.map((c, i) => <i key={i} title={`${m.residuals!.edges[i].toFixed(2)} to ${m.residuals!.edges[i + 1].toFixed(2)}: ${c}`} style={{ height: `${100 * c / Math.max(...m.residuals!.counts)}%` }} />)}</div>
        <p className="mute">From {m.residuals.edges[0].toFixed(2)} to {m.residuals.edges.at(-1)!.toFixed(2)}.</p></>}
      {m.abstention && (m.abstention.active
        ? <p>Ranges wider than 95% of calibration ranges count as insufficient evidence: low estimate, one post, capped spend. That is {pct(m.abstention.share_of_test)} of test posts.
          {m.abstention.mae_abstained !== null && m.abstention.mae_kept !== null && ` Error there ${m.abstention.mae_abstained.toFixed(3)}, elsewhere ${m.abstention.mae_kept.toFixed(3)}.${m.abstention.mae_abstained < m.abstention.mae_kept ? ' On these test posts, wide ranges were not less accurate.' : ''}`}</p>
        : <p>The wide-range abstention rule is off: the widest ranges were not clearly less accurate on the calibration data. Creators with too few posts are still capped as “not enough data”.</p>)}
    </>}
    <h2>Data quality and provenance</h2>
    {!e.data ? <p>No data-quality report. The synthetic demo does not write one.</p> : <div className="scroll"><table>
      <tbody>{Object.entries(e.data).map(([k, v]) => <tr key={k}><th>{k.replaceAll('_', ' ')}</th><td>{typeof v === 'object' ? JSON.stringify(v) : String(v)}</td></tr>)}</tbody></table></div>}
    {[['Plan test', e.plan_test], ['Language-model baseline', e.language_model]].map(([title, value]) => value ?
      <details key={title as string}><summary>{title as string}</summary><pre>{JSON.stringify(value, null, 2)}</pre></details> : null)}
  </>
}
