import { ATTENDANCE_STATUS, clockTime, duration, shortDay, weekdayName, workWeek } from '../../utils/attendance'
import Panel from '../common/Panel'

/**
 * "This week" strip and "Recent attendance" list from the employee dashboard design.
 *   days  — rows from GET /attendance/me/history (newest first)
 *   today — office date "YYYY-MM-DD"
 */
export function ThisWeek({ days, today }) {
  const byDate = Object.fromEntries(days.map((d) => [d.date, d]))
  return (
    <section>
      <h2 className="mb-3 text-[15px] font-semibold">This week</h2>
      <ol className="grid grid-cols-5 gap-2">
        {workWeek(today).map((date) => {
          const day = byDate[date]
          const isToday = date === today
          const label = date > today ? 'Upcoming'
            : isToday && !day?.check_in_at ? 'Today'
              : ATTENDANCE_STATUS[day?.status]?.label ?? '—'
          return (
            <li key={date} className={`rounded-panel border bg-surface px-3 py-2.5 ${isToday ? 'border-primary' : 'border-line'}`}>
              <p className="text-xs text-ink-secondary">{weekdayName(date)}</p>
              <p className="tabular mt-0.5 font-medium">{day?.check_in_at ? clockTime(day.check_in_at) : '—'}</p>
              <p className="truncate text-xs text-ink-secondary" title={label}>{label}</p>
            </li>
          )
        })}
      </ol>
    </section>
  )
}

export function RecentAttendance({ days, today, limit = 5 }) {
  const recent = days.filter((d) => d.date < today && d.status !== 'weekly_off').slice(0, limit)
  return (
    <section>
      <h2 className="mb-1 text-[15px] font-semibold">Recent attendance</h2>
      {recent.length === 0 ? (
        <p className="py-3 text-[13px] text-ink-secondary">Nothing yet. Your days appear here after you check in.</p>
      ) : (
        <ul className="divide-y divide-line">
          {recent.map((d) => (
            <li key={d.date} className="flex items-center justify-between gap-3 py-3">
              <span className="font-medium">{shortDay(d.date)}</span>
              <span className="tabular flex items-center gap-4 text-[13px] text-ink-secondary">
                {d.check_in_at
                  ? `${clockTime(d.check_in_at)} – ${d.check_out_at ? clockTime(d.check_out_at) : 'No check-out'}`
                  : ATTENDANCE_STATUS[d.status]?.label}
                <span className="w-16 text-right font-medium text-ink">{d.check_out_at ? duration(d.worked_minutes) : '—'}</span>
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

export function MonthSummary({ summary, monthLabel, action }) {
  const items = [
    ['present', summary.present],
    ['late', summary.late],
    ['absent', summary.absent],
    ['leave', summary.leave],
  ]
  return (
    <Panel title={`Monthly summary · ${monthLabel}`} action={action}>
      <dl className="flex flex-wrap gap-x-6 gap-y-2">
        {items.map(([key, value]) => (
          <div key={key} className="flex items-baseline gap-1.5">
            <dd className="tabular text-xl font-semibold">{value}</dd>
            <dt className="text-[13px] text-ink-secondary">{key}</dt>
          </div>
        ))}
        <div className="flex items-baseline gap-1.5">
          <dd className="tabular text-xl font-semibold">{summary.avg_worked_minutes == null ? '—' : duration(summary.avg_worked_minutes)}</dd>
          <dt className="text-[13px] text-ink-secondary">avg per day</dt>
        </div>
      </dl>
    </Panel>
  )
}
