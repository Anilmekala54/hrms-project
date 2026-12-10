import { ChevronLeft, ChevronRight, Clock, Download, FileSpreadsheet } from 'lucide-react'
import { useState } from 'react'
import { useSearchParams } from 'react-router'
import AttendanceBadge from '../components/attendance/AttendanceBadge'
import Alert from '../components/common/Alert'
import Button from '../components/common/Button'
import EmptyState from '../components/common/EmptyState'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import PageHeader from '../components/common/PageHeader'
import Spinner from '../components/common/Spinner'
import Tabs from '../components/common/Tabs'
import { usePageTitle } from '../components/layout/PageTitle'
import useApi from '../hooks/useApi'
import { exportMonthlyExcel, getDailyAttendance, getMonthlyAttendance } from '../services/attendanceService'
import { listDepartments } from '../services/departmentService'
import {
  ATTENDANCE_STATUS,
  addDays,
  addMonths,
  clockTime,
  duration,
  longDay,
  monthName,
} from '../utils/attendance'
import { downloadCsv } from '../utils/csv'
import { parseApiError } from '../utils/errors'

const TABS = [{ value: 'daily', label: 'Daily' }, { value: 'monthly', label: 'Monthly' }]
// Chips always shown on the daily view (as in the design); others appear when someone has that status
const MAIN_CHIPS = ['late', 'absent', 'missing_checkout', 'early_departure', 'on_leave']
const OTHER_CHIPS = ['not_checked_in', 'on_break', 'working', 'present', 'holiday', 'weekly_off']

const th = 'px-4 py-2.5 text-left text-xs font-medium text-ink-secondary'
const control =
  'h-11 rounded-control border border-line-strong bg-surface px-3 text-sm focus:outline-2 focus:-outline-offset-1 focus:outline-primary sm:h-9'
const arrow = 'rounded-control p-1.5 text-ink-secondary hover:bg-surface hover:text-ink disabled:opacity-30 disabled:hover:bg-transparent'

/**
 * Admin / HR attendance (design: "Attendance" with Daily and Monthly tabs).
 * The view lives in the URL (?tab=monthly&month=2026-11&department_id=3&status=late),
 * so refreshing or sharing the link keeps it.
 */
export default function Attendance() {
  usePageTitle('Attendance')
  const [params, setParams] = useSearchParams()
  const tab = params.get('tab') === 'monthly' ? 'monthly' : 'daily'
  const date = params.get('date') || ''
  const month = params.get('month') || ''
  const departmentId = params.get('department_id') || ''
  const statusFilter = params.get('status') || ''

  // Excel export (Monthly tab): loading flag + one success or error message
  const [exporting, setExporting] = useState(false)
  const [notice, setNotice] = useState('')
  const [exportError, setExportError] = useState('')

  const update = (changes) => {
    setNotice('')
    setExportError('')
    const next = new URLSearchParams(params)
    Object.entries(changes).forEach(([k, v]) => (v ? next.set(k, v) : next.delete(k)))
    setParams(next, { replace: true })
  }

  const departments = useApi(listDepartments)
  const report = useApi(
    () => (tab === 'daily'
      ? getDailyAttendance({ date, department_id: departmentId })
      : getMonthlyAttendance({ month, department_id: departmentId })),
    [tab, date, month, departmentId],
  )
  // Ignore a response from the other tab while the new one loads
  const data = report.data && (tab === 'daily') === ('rows' in report.data && 'counts' in report.data) ? report.data : null

  const exportCsv = () => exportDaily(data, statusFilter)

  // Downloads the month shown on screen, for the department chosen in the dropdown
  const exportExcel = async () => {
    setExporting(true)
    setNotice('')
    setExportError('')
    try {
      const filename = await exportMonthlyExcel({ month: data.start.slice(0, 7), department_id: departmentId })
      setNotice(`Downloaded ${filename}. Check your Downloads folder.`)
    } catch (error) {
      setExportError(parseApiError(error, 'Could not create the Excel file. Please try again.').message)
    } finally {
      setExporting(false)
    }
  }

  return (
    <>
      <PageHeader
        title="Attendance"
        subtitle="Spot problems quickly: exceptions are listed first"
        actions={tab === 'daily'
          ? <Button icon={Download} onClick={exportCsv} disabled={!data}>Export</Button>
          : <Button icon={FileSpreadsheet} onClick={exportExcel} loading={exporting} disabled={!data}>Export Excel</Button>}
      />
      {notice && <Alert tone="success" className="mb-4">{notice}</Alert>}
      {exportError && <Alert className="mb-4">{exportError}</Alert>}
      <Tabs tabs={TABS} value={tab} onChange={(value) => update({ tab: value === 'daily' ? '' : value, status: '' })} />

      {!data ? (
        report.error ? <LoadError message={report.error} onRetry={report.reload} /> : <FullPageSpinner />
      ) : tab === 'daily' ? (
        <DailyView data={data} loading={report.loading} statusFilter={statusFilter} update={update}
          filter={<DepartmentFilter value={departmentId} departments={departments.data ?? []} onChange={(v) => update({ department_id: v })} />} />
      ) : (
        <MonthlyView data={data} loading={report.loading} update={update}
          filter={<DepartmentFilter value={departmentId} departments={departments.data ?? []} onChange={(v) => update({ department_id: v })} />} />
      )}
    </>
  )
}

function DepartmentFilter({ value, departments, onChange }) {
  return (
    <select aria-label="Filter by department" value={value} onChange={(e) => onChange(e.target.value)} className={`${control} pr-8`}>
      <option value="">All departments</option>
      {departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
    </select>
  )
}

// ---------------------------------------------------------------- daily

function DailyView({ data, loading, statusFilter, update, filter }) {
  const isToday = data.date === data.today
  const rows = statusFilter ? data.rows.filter((r) => r.status === statusFilter) : data.rows
  const chips = [...MAIN_CHIPS, ...OTHER_CHIPS.filter((s) => data.counts[s] > 0)]
  const goTo = (day) => update({ date: day === data.today ? '' : day, status: '' })

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <div className="flex items-center gap-1">
          <button type="button" aria-label="Previous day" onClick={() => goTo(addDays(data.date, -1))} className={arrow}>
            <ChevronLeft size={18} />
          </button>
          <input type="date" aria-label="Date" value={data.date} max={data.today}
            onChange={(e) => e.target.value && e.target.value <= data.today && goTo(e.target.value)}
            className={`${control} w-40`} />
          <button type="button" aria-label="Next day" disabled={isToday} onClick={() => goTo(addDays(data.date, 1))} className={arrow}>
            <ChevronRight size={18} />
          </button>
        </div>
        <span className="mr-1 text-[13px] text-ink-secondary">{longDay(data.date)}{isToday && ' · Today'}</span>
        {loading && <Spinner className="text-muted" />}
        <div className="ml-auto">{filter}</div>
      </div>

      <div className="mb-4 flex flex-wrap gap-2" role="group" aria-label="Filter by status">
        <Chip active={!statusFilter} onClick={() => update({ status: '' })}>All · {data.total}</Chip>
        {chips.map((s) => (
          <Chip key={s} active={statusFilter === s} onClick={() => update({ status: statusFilter === s ? '' : s })}>
            {ATTENDANCE_STATUS[s].label} · {data.counts[s]}
          </Chip>
        ))}
      </div>

      {!data.is_working_day && (
        <p className="mb-3 text-[13px] text-ink-secondary">
          {data.holiday ? `Public holiday: ${data.holiday}.` : 'Weekly off day.'} Nobody is marked absent.
        </p>
      )}

      <div className="rounded-panel border border-line bg-surface">
        {rows.length === 0 ? (
          <EmptyState icon={Clock} title={data.total ? 'Nobody with this status' : 'No employees to show'}>
            {data.total ? 'Choose another filter above.' : 'Employees appear here from their joining date.'}
          </EmptyState>
        ) : (
          <>
            <div className="relative overflow-x-auto">
              <table className="w-full min-w-150 text-[13px]">
                <thead className="bg-page">
                  <tr className="border-b border-line">
                    <th className={th}>Employee</th>
                    <th className={`${th} hidden sm:table-cell`}>Department</th>
                    <th className={th}>Check-in</th>
                    <th className={th}>Check-out</th>
                    <th className={th}>Hours</th>
                    <th className={th}>Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {rows.map((r) => (
                    <tr key={r.employee_id} className="h-11">
                      <td className="px-4 py-2.5">
                        <span className="block text-sm font-medium">{r.full_name}</span>
                        <span className="block text-xs text-ink-secondary sm:hidden">{r.department}</span>
                      </td>
                      <td className="hidden px-4 py-2.5 text-ink-secondary sm:table-cell">{r.department}</td>
                      <td className="tabular px-4 py-2.5">{clockTime(r.check_in_at)}</td>
                      <td className="tabular px-4 py-2.5">{clockTime(r.check_out_at)}</td>
                      <td className="tabular px-4 py-2.5">
                        {duration(r.worked_minutes)}
                        {r.break_minutes > 0 && <span className="block text-xs text-ink-secondary">{duration(r.break_minutes)} break</span>}
                      </td>
                      <td className="space-x-1 px-4 py-2.5">
                        <AttendanceBadge status={r.status} />
                        {/* Late people who also left early show both */}
                        {r.status !== 'early_departure' && r.is_early_departure && <AttendanceBadge status="early_departure" />}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="border-t border-line px-4 py-3 text-[13px] text-ink-secondary">
              Showing {rows.length} of {data.total} employees · sorted by exceptions first
            </p>
          </>
        )}
      </div>
    </>
  )
}

function Chip({ active, onClick, children }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={[
        'tabular rounded-full border px-3 py-1 text-[13px] transition-colors',
        active ? 'border-primary bg-primary-tint font-medium text-primary' : 'border-line-strong bg-surface text-ink hover:bg-page',
      ].join(' ')}
    >
      {children}
    </button>
  )
}

// ---------------------------------------------------------------- monthly

function MonthlyView({ data, loading, update, filter }) {
  const shown = data.start.slice(0, 7)
  const isCurrent = shown === data.current_month
  const goTo = (m) => update({ month: m === data.current_month ? '' : m })

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <button type="button" aria-label="Previous month" onClick={() => goTo(addMonths(shown, -1))} className={arrow}>
          <ChevronLeft size={18} />
        </button>
        <span className="min-w-36 text-center text-sm font-medium">{monthName(shown)}</span>
        <button type="button" aria-label="Next month" disabled={isCurrent} onClick={() => goTo(addMonths(shown, 1))} className={arrow}>
          <ChevronRight size={18} />
        </button>
        <span className="text-[13px] text-ink-secondary">{data.working_days_so_far} working days so far</span>
        {loading && <Spinner className="text-muted" />}
        <div className="ml-auto">{filter}</div>
      </div>

      <div className="rounded-panel border border-line bg-surface">
        {data.rows.length === 0 ? (
          <EmptyState icon={Clock} title="No employees to show" />
        ) : (
          <div className="relative overflow-x-auto">
            <table className="w-full min-w-150 text-[13px]">
              <thead className="bg-page">
                <tr className="border-b border-line">
                  <th className={th}>Employee · {monthName(shown).split(' ')[0]}</th>
                  <th className={th}>Present</th>
                  <th className={th}>Late</th>
                  <th className={th}>Absent</th>
                  <th className={`${th} hidden md:table-cell`}>Early departure</th>
                  <th className={`${th} hidden md:table-cell`}>Missing check-out</th>
                  <th className={th}>Leave</th>
                  <th className={th}>Avg hours</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {data.rows.map((r) => (
                  <tr key={r.employee_id} className="h-11">
                    <td className="px-4 py-2.5 text-sm font-medium">{r.full_name}</td>
                    <td className="tabular px-4 py-2.5">{r.present}</td>
                    <td className={`tabular px-4 py-2.5 ${r.late ? 'text-warning' : ''}`}>{r.late}</td>
                    <td className={`tabular px-4 py-2.5 ${r.absent ? 'text-error' : ''}`}>{r.absent}</td>
                    <td className="tabular hidden px-4 py-2.5 md:table-cell">{r.early_departure}</td>
                    <td className="tabular hidden px-4 py-2.5 md:table-cell">{r.missing_checkout}</td>
                    <td className="tabular px-4 py-2.5">{r.leave}</td>
                    <td className="tabular px-4 py-2.5">{hours(r.avg_worked_minutes)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  )
}

const hours = (minutes) => (minutes == null ? '—' : `${(minutes / 60).toFixed(1)}h`)

// ---------------------------------------------------------------- daily export (CSV, opens in Excel)

function exportDaily(data, statusFilter) {
  const rows = statusFilter ? data.rows.filter((r) => r.status === statusFilter) : data.rows
  downloadCsv(
    `attendance-${data.date}.csv`,
    ['Employee ID', 'Employee', 'Department', 'Designation', 'Check-in', 'Check-out', 'Worked', 'Break', 'Status'],
    rows.map((r) => [r.employee_code, r.full_name, r.department, r.designation, clockTime(r.check_in_at),
      clockTime(r.check_out_at), duration(r.worked_minutes), duration(r.break_minutes), ATTENDANCE_STATUS[r.status].label]),
  )
}
