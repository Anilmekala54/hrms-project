import { ChartColumn, CircleAlert, CircleCheck, CircleX, Clock, LogOut, Plane, Timer } from 'lucide-react'
import { duration, monthName } from '../../utils/attendance'
import Alert from '../common/Alert'
import Button from '../common/Button'
import Spinner from '../common/Spinner'

const TILES = [
  { key: 'present', label: 'Present', icon: CircleCheck, color: 'text-success' },
  { key: 'absent', label: 'Absent', icon: CircleX, color: 'text-error' },
  { key: 'leave', label: 'Leave', icon: Plane, color: 'text-info' },
  { key: 'late', label: 'Late', icon: Clock, color: 'text-warning' },
  { key: 'early_departure', label: 'Early departure', icon: LogOut, color: 'text-warning' },
  { key: 'missing_checkout', label: 'Missing check-out', icon: CircleAlert, color: 'text-error' },
]

/**
 * One employee's month in numbers: 6 tiles + average working hours.
 * `month` is the useApi() result of getEmployeeMonth(). Used on the Overview and Attendance tabs.
 */
export default function AttendanceSummaryCard({ month, columns = 3 }) {
  const data = month.data
  const grid = columns === 6 ? 'grid-cols-2 sm:grid-cols-3 xl:grid-cols-6' : 'grid-cols-2 sm:grid-cols-3'

  return (
    <section className="rounded-panel border border-line bg-surface">
      <div className="flex items-center justify-between gap-3 border-b border-line px-5 py-4">
        <h3 className="flex items-center gap-2.5 text-[15px] font-semibold">
          <ChartColumn size={18} className="text-ink-secondary" aria-hidden="true" />
          Attendance summary{data && ` (${monthName(data.month)})`}
        </h3>
        {month.loading && <Spinner className="text-muted" />}
      </div>

      {month.error ? (
        <div className="p-5">
          <Alert>{month.error}</Alert>
          <Button variant="secondary" size="sm" className="mt-3" onClick={month.reload}>Try again</Button>
        </div>
      ) : (
        <>
          {/* 1px gaps over a grey background draw the lines between tiles */}
          <div className={`grid gap-px border-b border-line bg-line ${grid}`}>
            {TILES.map(({ key, label, icon: Icon, color }) => (
              <div key={key} className="flex items-start justify-between gap-2 bg-surface px-5 py-4">
                <div>
                  <p className="tabular text-xl font-semibold">{data ? data.summary[key] : '–'}</p>
                  <p className="mt-0.5 text-[13px] text-ink-secondary">{label}</p>
                </div>
                <Icon size={20} className={`shrink-0 ${color}`} aria-hidden="true" />
              </div>
            ))}
          </div>
          <div className="flex items-center justify-between gap-3 px-5 py-4">
            <span className="flex items-center gap-2.5 font-medium">
              <Timer size={18} className="text-ink-secondary" aria-hidden="true" />
              Average working hours
            </span>
            <span className="tabular font-semibold">{data ? duration(data.summary.avg_worked_minutes) : '–'}</span>
          </div>
        </>
      )}
    </section>
  )
}
