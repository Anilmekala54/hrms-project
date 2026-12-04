import { days } from '../../utils/leave'
import Panel from '../common/Panel'

/** "Leave balance" bars from the employee dashboard design: "7 of 12 days left". */
export default function LeaveBalances({ balances, action }) {
  return (
    <Panel title="Leave balance" action={action}>
      <ul className="space-y-4">
        {balances.map((b) => {
          const percent = b.allowance ? Math.max(0, (b.available / b.allowance) * 100) : 0
          return (
            <li key={b.leave_type.id}>
              <div className="flex items-baseline justify-between gap-3 text-[13px]">
                <span>{b.leave_type.name}</span>
                <span className="text-ink-secondary">
                  <strong className="tabular font-semibold text-ink">{days(b.available)}</strong> of {b.allowance} days left
                  {b.pending > 0 && <span className="text-warning"> · {days(b.pending)} pending</span>}
                </span>
              </div>
              <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-neutral-tint" aria-hidden="true">
                <div className="h-full rounded-full bg-primary" style={{ width: `${percent}%` }} />
              </div>
            </li>
          )
        })}
      </ul>
    </Panel>
  )
}
