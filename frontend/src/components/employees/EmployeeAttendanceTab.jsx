import { ChevronLeft, ChevronRight, Clock, FileSpreadsheet } from 'lucide-react'
import AttendanceBadge from '../attendance/AttendanceBadge'
import useApi from '../../hooks/useApi'
import useExcelDownload from '../../hooks/useExcelDownload'
import { exportEmployeeMonthExcel, getEmployeeMonth } from '../../services/attendanceService'
import { addMonths, clockTime, currentMonth, dayRemarks, duration, monthName, weekdayName } from '../../utils/attendance'
import { formatDate } from '../../utils/format'
import Alert from '../common/Alert'
import Button from '../common/Button'
import EmptyState from '../common/EmptyState'
import AttendanceSummaryCard from './AttendanceSummaryCard'

const th = 'px-4 py-2.5 text-left text-xs font-medium whitespace-nowrap text-ink-secondary'
const td = 'tabular px-4 py-2.5 whitespace-nowrap'
const arrow =
  'rounded-control p-1.5 text-ink-secondary hover:bg-surface hover:text-ink disabled:opacity-30 disabled:hover:bg-transparent'
const control =
  'h-11 rounded-control border border-line-strong bg-surface px-3 text-sm focus:outline-2 focus:-outline-offset-1 focus:outline-primary sm:h-9'
const QUIET_DAYS = ['weekly_off', 'holiday']

/**
 * Employee Details > Attendance tab: pick a month, see the numbers and every day.
 * Data: GET /api/attendance/employees/{id}?month=YYYY-MM (Admin/HR only).
 * `month` comes from the URL ('' = this month).
 */
export default function EmployeeAttendanceTab({ employee, month, onMonthChange }) {
  const thisMonth = currentMonth()
  const shown = month || thisMonth
  const joiningMonth = employee.joining_date.slice(0, 7)
  const result = useApi(() => getEmployeeMonth(employee.id, { month: shown }), [employee.id, shown])
  const excel = useExcelDownload()
  const data = result.data?.month === shown ? result.data : null // ignore the old month while the new one loads
  const days = data ? [...data.days].reverse() : [] // the API sends newest first; show oldest first, like the Excel file

  const goTo = (value) => {
    if (!value || value < joiningMonth || value > thisMonth) return
    excel.clear()
    onMonthChange(value === thisMonth ? '' : value)
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <button type="button" aria-label="Previous month" disabled={shown <= joiningMonth}
          onClick={() => goTo(addMonths(shown, -1))} className={arrow}>
          <ChevronLeft size={18} />
        </button>
        <input type="month" aria-label="Month" value={shown} min={joiningMonth} max={thisMonth}
          onChange={(e) => goTo(e.target.value)} className={`${control} w-44`} />
        <button type="button" aria-label="Next month" disabled={shown >= thisMonth}
          onClick={() => goTo(addMonths(shown, 1))} className={arrow}>
          <ChevronRight size={18} />
        </button>
        <Button icon={FileSpreadsheet} className="ml-auto" loading={excel.busy} disabled={!data}
          onClick={() => excel.run(() => exportEmployeeMonthExcel(employee.id, shown))}>
          Export Excel
        </Button>
      </div>
      {excel.notice && <Alert tone="success">{excel.notice}</Alert>}
      {excel.error && <Alert>{excel.error}</Alert>}

      <AttendanceSummaryCard month={{ ...result, data }} columns={6} />

      {data && (
        <section className="rounded-panel border border-line bg-surface">
          <div className="flex flex-wrap items-baseline justify-between gap-2 px-5 py-4">
            <h3 className="text-[15px] font-semibold">Daily attendance · {monthName(shown)}</h3>
            <span className="text-[13px] text-ink-secondary">{days.length} days · oldest first</span>
          </div>
          {days.length === 0 ? (
            <EmptyState icon={Clock} title="No days to show">
              Days appear from the joining date ({formatDate(employee.joining_date)}) up to today.
            </EmptyState>
          ) : (
            <div className="relative overflow-x-auto">
              <table className="w-full min-w-200 text-[13px]">
                <thead className="bg-page">
                  <tr className="border-y border-line">
                    <th className={th}>Date</th>
                    <th className={th}>Day</th>
                    <th className={th}>Check-in</th>
                    <th className={th}>Check-out</th>
                    <th className={th}>Worked hours</th>
                    <th className={th}>Break</th>
                    <th className={th}>Status</th>
                    <th className={th}>Remarks</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {days.map((d) => (
                    <tr key={d.date} className={QUIET_DAYS.includes(d.status) ? 'bg-page/60 text-ink-secondary' : ''}>
                      <td className={`${td} font-medium`}>{formatDate(d.date)}</td>
                      <td className={`${td} text-ink-secondary`}>{weekdayName(d.date)}</td>
                      <td className={td}>{clockTime(d.check_in_at)}</td>
                      <td className={td}>{clockTime(d.check_out_at)}</td>
                      <td className={td}>{duration(d.worked_minutes)}</td>
                      <td className={td}>{d.break_minutes ? duration(d.break_minutes) : '—'}</td>
                      <td className="space-x-1 px-4 py-2.5 whitespace-nowrap">
                        <AttendanceBadge status={d.status} />
                        {/* Late people who also left early show both */}
                        {d.status !== 'early_departure' && d.is_early_departure && <AttendanceBadge status="early_departure" />}
                      </td>
                      <td className="min-w-48 px-4 py-2.5 text-ink-secondary">{dayRemarks(d) || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}
    </div>
  )
}
