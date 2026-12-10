import { Building2 } from 'lucide-react'
import { formatDate } from '../../utils/format'
import EmptyState from '../common/EmptyState'
import StatStrip from '../common/StatStrip'

const th = 'px-4 py-2.5 text-left text-xs font-medium whitespace-nowrap text-ink-secondary'
const td = 'tabular px-4 py-2.5 whitespace-nowrap'
const rate = (value) => (value == null ? '—' : `${value.toFixed(1)}%`)
const days = (n) => (Number.isInteger(n) ? n : n.toFixed(1))

/**
 * Reports > Department tab: people and attendance side by side, one row per department.
 * `data` = { start, end, working_days, attendance, people, rows } from getDepartmentReport().
 */
export default function DepartmentReport({ data, scope }) {
  const { attendance, people, rows } = data
  const rated = rows.filter((r) => r.attendance_rate != null)
  const lowest = rated.length > 1 ? rated.reduce((a, b) => (b.attendance_rate < a.attendance_rate ? b : a)) : null

  return (
    <div className="space-y-4">
      <p className="text-[13px] text-ink-secondary">
        {scope} · {formatDate(data.start)} – {formatDate(data.end)} · {data.working_days} working day{data.working_days === 1 ? '' : 's'} so far
      </p>

      <StatStrip
        stats={[
          { label: 'Departments', value: rows.length, note: 'With employees in this range' },
          { label: 'Headcount', value: people.summary.headcount, note: `${people.summary.joined} joined in range` },
          { label: 'Avg attendance', value: rate(attendance.summary.attendance_rate), note: scope },
          lowest
            ? { label: 'Lowest attendance', value: rate(lowest.attendance_rate), noteTone: 'warning', note: lowest.department }
            : { label: 'Lowest attendance', value: '—', note: 'Needs 2+ departments with data' },
        ]}
      />

      <section className="rounded-panel border border-line bg-surface">
        <div className="flex flex-wrap items-baseline justify-between gap-2 px-5 py-4">
          <h2 className="text-[15px] font-semibold">Departments</h2>
          <span className="text-[13px] text-ink-secondary">
            Attendance = present ÷ (present + absent). Leave and holidays are not counted.
          </span>
        </div>
        {rows.length === 0 ? (
          <EmptyState icon={Building2} title="No departments with employees in this range" />
        ) : (
          <div className="relative overflow-x-auto">
            <table className="w-full min-w-220 text-[13px]">
              <thead className="bg-page">
                <tr className="border-y border-line">
                  <th className={th}>Department</th>
                  <th className={th}>Headcount</th>
                  <th className={th}>Joined</th>
                  <th className={th}>Avg attendance</th>
                  <th className={th}>Present</th>
                  <th className={th}>Absent</th>
                  <th className={th}>Late</th>
                  <th className={th}>Missing check-out</th>
                  <th className={th}>Leave days</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {rows.map((d) => (
                  <tr key={d.department_id} className="h-11">
                    <td className="px-4 py-2.5 text-sm font-medium whitespace-nowrap">{d.department}</td>
                    <td className={td}>{d.headcount}</td>
                    <td className={`${td} ${d.joined ? 'text-success' : ''}`}>{d.joined}</td>
                    <td className={td}>
                      <div className="flex items-center gap-3">
                        <span className="w-12">{rate(d.attendance_rate)}</span>
                        {d.attendance_rate != null && (
                          <span className="hidden h-1.5 w-24 overflow-hidden rounded-full bg-neutral-tint sm:block" aria-hidden="true">
                            <span className="block h-full rounded-full bg-primary" style={{ width: `${d.attendance_rate}%` }} />
                          </span>
                        )}
                      </div>
                    </td>
                    <td className={td}>{d.present}</td>
                    <td className={`${td} ${d.absent ? 'text-error' : ''}`}>{d.absent}</td>
                    <td className={`${td} ${d.late ? 'text-warning' : ''}`}>{d.late}</td>
                    <td className={td}>{d.missing_checkout}</td>
                    <td className={td}>{days(d.leave)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}
