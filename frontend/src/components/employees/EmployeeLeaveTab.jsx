import { CalendarDays } from 'lucide-react'
import { Link } from 'react-router'
import useApi from '../../hooks/useApi'
import { getEmployeeBalances, getEmployeeLeaveRequests } from '../../services/leaveService'
import { currentMonth } from '../../utils/attendance'
import { formatDate, formatDateTime } from '../../utils/format'
import { LEAVE_STATUS, days } from '../../utils/leave'
import Alert from '../common/Alert'
import Badge from '../common/Badge'
import Button from '../common/Button'
import EmptyState from '../common/EmptyState'
import Spinner from '../common/Spinner'

const th = 'px-4 py-2.5 text-left text-xs font-medium whitespace-nowrap text-ink-secondary'
const control =
  'h-11 rounded-control border border-line-strong bg-surface px-3 pr-8 text-sm focus:outline-2 focus:-outline-offset-1 focus:outline-primary sm:h-9'

/**
 * Employee Details > Leave tab (Admin / HR).
 * Balances: GET /api/leave/employees/{id}/balances?year=
 * Requests: GET /api/leave/employees/{id}/requests (shown for the chosen year)
 * `year` comes from the URL ('' = this year).
 */
export default function EmployeeLeaveTab({ employee, year, onYearChange }) {
  const thisYear = Number(currentMonth().slice(0, 4))
  const shown = Number(year) || thisYear
  // From the joining year up to next year (leave can be applied up to a year ahead)
  const firstYear = Math.min(Number(employee.joining_date.slice(0, 4)), thisYear)
  const years = []
  for (let y = thisYear + 1; y >= firstYear; y -= 1) years.push(y)

  const balances = useApi(() => getEmployeeBalances(employee.id, shown), [employee.id, shown])
  const requests = useApi(() => getEmployeeLeaveRequests(employee.id), [employee.id])
  // Balances count requests by the year they start in, so the table does the same
  const rows = (requests.data ?? []).filter((r) => r.start_date.startsWith(String(shown)))
  const pending = rows.filter((r) => r.status === 'pending').length

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <label className="flex items-center gap-2 text-[13px] text-ink-secondary">
          Year
          <select value={shown} onChange={(e) => onYearChange(Number(e.target.value) === thisYear ? '' : e.target.value)}
            className={`${control} text-ink`}>
            {years.map((y) => <option key={y} value={y}>{y}</option>)}
          </select>
        </label>
        {(balances.loading || requests.loading) && <Spinner className="text-muted" />}
      </div>

      {/* Balance cards: one per leave type */}
      {balances.error ? (
        <ErrorBox message={balances.error} onRetry={balances.reload} />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {(balances.data?.year === shown ? balances.data.balances : []).map((b) => (
            <BalanceCard key={b.leave_type.id} balance={b} />
          ))}
        </div>
      )}

      {/* Request history */}
      <section className="rounded-panel border border-line bg-surface">
        <div className="flex flex-wrap items-baseline justify-between gap-2 px-5 py-4">
          <h3 className="text-[15px] font-semibold">Leave requests · {shown}</h3>
          {pending > 0 && (
            <Link to="/leave" className="text-[13px] text-primary hover:underline">
              {pending} pending · approve or reject in Leave Management
            </Link>
          )}
        </div>
        {requests.error ? (
          <div className="px-5 pb-5"><ErrorBox message={requests.error} onRetry={requests.reload} /></div>
        ) : !requests.data ? null : rows.length === 0 ? (
          <EmptyState icon={CalendarDays} title={`No leave requests in ${shown}`}>
            Requests {employee.first_name} makes appear here with their status.
          </EmptyState>
        ) : (
          <div className="relative overflow-x-auto">
            <table className="w-full min-w-200 text-[13px]">
              <thead className="bg-page">
                <tr className="border-y border-line">
                  <th className={th}>Leave type</th>
                  <th className={th}>Start date</th>
                  <th className={th}>End date</th>
                  <th className={th}>Days</th>
                  <th className={th}>Reason</th>
                  <th className={th}>Status</th>
                  <th className={th}>Approved / rejected by</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {rows.map((r) => {
                  const meta = LEAVE_STATUS[r.status] ?? { label: r.status, tone: 'neutral' }
                  return (
                    <tr key={r.id} className="align-top">
                      <td className="px-4 py-3 font-medium whitespace-nowrap">{r.leave_type.name}</td>
                      <td className="tabular px-4 py-3 whitespace-nowrap">{formatDate(r.start_date)}</td>
                      <td className="tabular px-4 py-3 whitespace-nowrap">{formatDate(r.end_date)}</td>
                      <td className="tabular px-4 py-3 whitespace-nowrap">{days(r.days)}{r.half_day && ' (half day)'}</td>
                      <td className="max-w-xs px-4 py-3 break-words text-ink-secondary">{r.reason}</td>
                      <td className="px-4 py-3"><Badge tone={meta.tone}>{meta.label}</Badge></td>
                      <td className="px-4 py-3">
                        {r.decided_by_name ? (
                          <>
                            <span className="block">{r.decided_by_name}</span>
                            <span className="block text-xs text-ink-secondary">{formatDateTime(r.decided_at)}</span>
                            {r.decision_note && <span className="mt-0.5 block text-xs text-ink-secondary">“{r.decision_note}”</span>}
                          </>
                        ) : (
                          <span className="text-muted">—</span>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}

/** Allowance, used, pending and available for one leave type, with a bar (used = blue, pending = amber). */
function BalanceCard({ balance: b }) {
  const pct = (n) => (b.allowance ? Math.min(100, Math.max(0, (n / b.allowance) * 100)) : 0)
  return (
    <section className="rounded-panel border border-line bg-surface p-5">
      <div className="flex items-baseline justify-between gap-3">
        <h3 className="text-[15px] font-semibold">{b.leave_type.name}</h3>
        <span className="text-[13px] text-ink-secondary">{b.allowance} days / year</span>
      </div>
      <p className="mt-3">
        <span className="tabular text-2xl font-semibold">{days(b.available)}</span>
        <span className="ml-1.5 text-[13px] text-ink-secondary">available</span>
      </p>
      <div className="mt-2 flex h-1.5 overflow-hidden rounded-full bg-neutral-tint" aria-hidden="true">
        <div className="h-full bg-primary" style={{ width: `${pct(b.used)}%` }} />
        <div className="h-full bg-warning/60" style={{ width: `${pct(b.pending)}%` }} />
      </div>
      <dl className="mt-3 grid grid-cols-3 gap-2 text-[13px]">
        <div><dt className="text-ink-secondary">Total</dt><dd className="tabular font-medium">{b.allowance}</dd></div>
        <div><dt className="text-ink-secondary">Used</dt><dd className="tabular font-medium">{days(b.used)}</dd></div>
        <div><dt className="text-ink-secondary">Pending</dt><dd className="tabular font-medium text-warning">{days(b.pending)}</dd></div>
      </dl>
    </section>
  )
}

function ErrorBox({ message, onRetry }) {
  return (
    <div>
      <Alert>{message}</Alert>
      <Button variant="secondary" size="sm" className="mt-3" onClick={onRetry}>Try again</Button>
    </div>
  )
}
