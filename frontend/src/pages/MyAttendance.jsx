import { ChevronLeft, ChevronRight, Clock } from 'lucide-react'
import { useSearchParams } from 'react-router'
import AttendanceBadge from '../components/attendance/AttendanceBadge'
import EmptyState from '../components/common/EmptyState'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import PageHeader from '../components/common/PageHeader'
import Spinner from '../components/common/Spinner'
import StatStrip from '../components/common/StatStrip'
import { usePageTitle } from '../components/layout/PageTitle'
import useApi from '../hooks/useApi'
import { getMyHistory, getMyToday } from '../services/attendanceService'
import { addMonths, clockTime, duration, monthName, shortDay } from '../utils/attendance'

const th = 'px-4 py-2.5 text-left text-xs font-medium text-ink-secondary'
const arrow = 'rounded-control p-1.5 text-ink-secondary hover:bg-surface hover:text-ink disabled:opacity-30 disabled:hover:bg-transparent'

/** The employee's own month (design page 20). ?month=2026-11 shows another month. */
export default function MyAttendance() {
  usePageTitle('My Attendance')
  const [params, setParams] = useSearchParams()
  const month = params.get('month') || ''
  const today = useApi(getMyToday)
  const history = useApi(() => getMyHistory({ month }), [month])

  if ((history.loading && !history.data) || (today.loading && !today.data)) return <FullPageSpinner />
  if (history.error || today.error) {
    return <LoadError message={history.error || today.error} onRetry={() => { history.reload(); today.reload() }} />
  }

  const shown = history.data.start.slice(0, 7)
  const current = today.data.date.slice(0, 7)
  const { summary, days } = history.data
  const goTo = (m) => setParams(m === current ? {} : { month: m }, { replace: true })

  return (
    <>
      <PageHeader title="My Attendance" subtitle={monthName(shown)} />

      <div className="mb-4 flex items-center gap-2">
        <button type="button" aria-label="Previous month" onClick={() => goTo(addMonths(shown, -1))} className={arrow}>
          <ChevronLeft size={18} />
        </button>
        <span className="min-w-36 text-center text-sm font-medium">{monthName(shown)}</span>
        <button type="button" aria-label="Next month" disabled={shown >= current} onClick={() => goTo(addMonths(shown, 1))} className={arrow}>
          <ChevronRight size={18} />
        </button>
        {history.loading && <Spinner className="text-muted" />}
      </div>

      <div className="space-y-6">
        <StatStrip
          columns={5}
          stats={[
            { label: 'Present', value: summary.present },
            { label: 'Late', value: summary.late, noteTone: 'warning', note: summary.early_departure ? `${summary.early_departure} left early` : null },
            { label: 'Absent', value: summary.absent },
            { label: 'Missing check-out', value: summary.missing_checkout },
            { label: 'Avg hours', value: summary.avg_worked_minutes == null ? '—' : `${(summary.avg_worked_minutes / 60).toFixed(1)}h` },
          ]}
        />

        <div className="rounded-panel border border-line bg-surface">
          {days.length === 0 ? (
            <EmptyState icon={Clock} title="No working days in this month yet">
              Days appear here from your joining date.
            </EmptyState>
          ) : (
            <div className="relative overflow-x-auto">
              <table className="w-full min-w-140 text-[13px]">
                <thead className="bg-page">
                  <tr className="border-b border-line">
                    <th className={th}>Date</th>
                    <th className={th}>Check-in</th>
                    <th className={th}>Check-out</th>
                    <th className={`${th} hidden sm:table-cell`}>Breaks</th>
                    <th className={th}>Hours</th>
                    <th className={th}>Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {days.map((d) => (
                    <tr key={d.date} className="h-11">
                      <td className="px-4 py-2.5 text-sm font-medium">{shortDay(d.date)}</td>
                      <td className="tabular px-4 py-2.5">{clockTime(d.check_in_at)}</td>
                      <td className="tabular px-4 py-2.5">{clockTime(d.check_out_at)}</td>
                      <td className="tabular hidden px-4 py-2.5 sm:table-cell">{d.break_minutes ? duration(d.break_minutes) : '—'}</td>
                      <td className="tabular px-4 py-2.5">{duration(d.worked_minutes)}</td>
                      <td className="space-x-1 px-4 py-2.5">
                        <AttendanceBadge status={d.status} />
                        {d.status !== 'early_departure' && d.is_early_departure && <AttendanceBadge status="early_departure" />}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
        <p className="text-[13px] text-ink-secondary">
          Forgot to check out? That day shows as "Missing check-out". Let HR know so they are aware.
        </p>
      </div>
    </>
  )
}
