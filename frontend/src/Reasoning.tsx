import { n, Plan } from './api'

export default function Reasoning({ plan }: { plan: Plan }) {
  const conflicts = plan.resolution?.conflicts ?? []
  return <>
    {plan.effects && <h3>What each agent changed</h3>}
    <div className="trio">{plan.effects?.map(e => <div key={e.agent}><b>{e.agent}</b>
      <p>{e.changed.length ? `${e.changed.length} creator(s) differ without ${e.without}.` : `The picks are the same without ${e.without}.`}
        {!!e.views && ` Keeping it changes predicted views by ${n(e.views)}.`}</p>
      {e.changed.length > 0 && <details><summary>Which</summary>{e.changed.map(x => <p className="mute" key={x.creator}>Creator {x.creator}: {x.with} post(s), {x.without} without</p>)}</details>}
    </div>)}</div>
    {conflicts.length > 0 && <h3>Disagreements</h3>}
    {conflicts.map(c => <p key={c.creator}><b>Creator {c.creator}</b> got {c.posts} post(s). {c.for}.
      {c.against.map(a => ` ${a.agent}: ${a.says}. Rule: ${a.rule}${a.would_change ? ` This changes if ${a.would_change}` : ''}`).join('')}</p>)}
  </>
}
