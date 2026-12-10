import { BarChart3, Download, FileSpreadsheet } from 'lucide-react'
import { useSearchParams } from 'react-router'
import Alert from '../components/common/Alert'
import Button from '../components/common/Button'
import EmptyState from '../components/common/EmptyState'
import LoadError from '../components/common/LoadError'
import PageHeader from '../components/common/PageHeader'
import Spinner from '../components/common/Spinner'
import StatStrip from '../components/common/StatStrip'
import Tabs from '../components/common/Tabs'
import DepartmentReport from '../components/reports/DepartmentReport'
import EmployeeReport from '../components/reports/EmployeeReport'
import { usePageTitle } from '../components/layout/PageTitle'
import useApi from '../hooks/useApi'
import useExcelDownload from '../hooks/useExcelDownload'
import { exportMonthlyExcel } from '../services/attendanceService'
import { listDepartments } from '../services/departmentService'
import { getAttendanceReport, getDepartmentReport, getEmployeeReport } from '../services/reportService'
import { addMonths, currentMonth, monthName } from '../utils/attendance'
import { formatDate } from '../utils/format'
import { exportDepartmentCsv, exportEmployeeCsv } from '../utils/reportCsv'

// The Leave report is added as another tab later.
const TABS = [
  { value: 'attendance', label: 'Attendance' },
  { value: 'employees', label: 'Employee' },
  { value: 'departments', label: 'Department' },
]
const LOADERS = { attendance: getAttendanceReport, employees: getEmployeeReport, departments: getDepartmentReport }
const MAX_RANGE_DAYS = 92 // the same limit as the backend

const th = 'px-4 py-2.5 text-left text-xs font-medium whitespace-nowrap text-ink-secondary'
const td = 'tabular px-4 py-2.5 whitespace-nowrap'
const control =
  'h-11 rounded-control border border-line-strong bg-surface px-3 text-sm focus:outline-2 focus:-outline-offset-1 focus:outline-primary sm:h-9'

// ---------------------------------------------------------------- date helpers

/** "2026-12" -> { start: "2026-12-01", end: "2026-12-31" } */
function monthRange(month) {
  const [y, m] = month.split('-').map(Number)
  const lastDay = new Date(y, m, 0).getDate()
  return { start: `${month}-01`, end: `${month}-${String(lastDay).padStart(2, '0')}` }
}

/** Days from start to end, both included ("2026-12-01", "2026-12-31" -> 31) */
function daysInRange(start, end) {
  const toUtc = (iso) => Date.UTC(...iso.split('-').map((n, i) => (i === 1 ? n - 1 : Number(n))))
  return Math.round((toUtc(end) - toUtc(start)) / 86400000) + 1
}

/** The month, when the range is exactly one whole calendar month; otherwise null */
function wholeMonth(start, end) {
  const month = start.slice(0, 7)
  const range = monthRange(month)
  return range.start === start && range.end === end ? month : null
}

/**
 * Reports (Admin / HR). The tab and filters live in the URL
 * (?type=employees&start=2026-11-01&end=2026-11-30&department_id=3), so a refresh or a shared
 * link keeps them. The date range and department are shared by every tab.
 */
export default function Reports() {
  usePageTitle('Reports')
  const [params, setParams] = useSearchParams()
  const thisMonth = currentMonth()
  const defaults = monthRange(thisMonth)
  const start = params.get('start') || defaults.start
  const end = params.get('end') || defaults.end
  const departmentId = params.get('department_id') || ''
  const tab = LOADERS[params.get('type')] ? params.get('type') : 'attendance'

  // Check the range here too, so the person sees the problem next to the dates
  const rangeError = end < start
    ? "The end date can't be before the start date."
    : daysInRange(start, end) > MAX_RANGE_DAYS
      ? `Choose a range of at most ${MAX_RANGE_DAYS} days.`
      : ''

  const departments = useApi(listDepartments)
  const report = useApi(() => {
    if (rangeError) return Promise.resolve(null)
    return LOADERS[tab]({ start, end, department_id: departmentId }).then((result) => ({ tab, result }))
  }, [tab, start, end, departmentId, rangeError])
  // While another tab's report loads, don't show the old one (each tab has its own shape)
  const data = report.data?.tab === tab ? report.data.result : null
  const excel = useExcelDownload()
  const excelMonth = rangeError ? null : wholeMonth(start, end)

  const update = (changes) => {
    excel.clear()
    const next = new URLSearchParams(params)
    Object.entries(changes).forEach(([k, v]) => (v ? next.set(k, v) : next.delete(k)))
    setParams(next, { replace: true })
  }
  const pickMonth = (month) => update(month === thisMonth ? { start: '', end: '' } : monthRange(month))
  const lastMonth = addMonths(thisMonth, -1)
  const departmentName = departments.data?.find((d) => String(d.id) === departmentId)?.name
  const scope = departmentName ?? 'All departments'

  return (
    <>
      <PageHeader title="Reports" subtitle="Filter, review and export" />
      <Tabs tabs={TABS} value={tab} onChange={(v) => update({ type: v === 'attendance' ? '' : v })} label="Report types" />

      {/* Filters + export */}
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <label className="flex flex-col gap-1 text-[13px] text-ink-secondary">
          From
          <input type="date" value={start} max={end} onChange={(e) => e.target.value && update({ start: e.target.value, end })}
            className={`${control} text-ink`} />
        </label>
        <label className="flex flex-col gap-1 text-[13px] text-ink-secondary">
          To
          <input type="date" value={end} min={start} onChange={(e) => e.target.value && update({ start, end: e.target.value })}
            className={`${control} text-ink`} />
        </label>
        <div className="flex gap-2">
          <QuickPick active={excelMonth === thisMonth} onClick={() => pickMonth(thisMonth)}>This month</QuickPick>
          <QuickPick active={excelMonth === lastMonth} onClick={() => pickMonth(lastMonth)}>Last month</QuickPick>
        </div>
        <label className="flex flex-col gap-1 text-[13px] text-ink-secondary">
          Department
          <select value={departmentId} onChange={(e) => update({ department_id: e.target.value })}
            className={`${control} pr-8 text-ink`}>
            <option value="">All departments</option>
            {(departments.data ?? []).map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
          </select>
        </label>
        {report.loading && <Spinner className="mb-2.5 text-muted" />}

        <div className="ml-auto flex flex-col items-end gap-1">
          {tab === 'attendance' ? (
            <>
              <Button
                variant="secondary"
                icon={FileSpreadsheet}
                loading={excel.busy}
                disabled={!excelMonth}
                onClick={() => excel.run(() => exportMonthlyExcel({ month: excelMonth, department_id: departmentId }))}
              >
                Export Excel
              </Button>
              {!excelMonth && <span className="text-xs text-muted">Excel export works for one whole month</span>}
            </>
          ) : (
            <Button variant="secondary" icon={Download} disabled={!data}
              onClick={() => (tab === 'employees' ? exportEmployeeCsv : exportDepartmentCsv)(data, scope)}>
              Export CSV
            </Button>
          )}
        </div>
      </div>

      {rangeError && <Alert className="mb-4">{rangeError}</Alert>}
      {excel.notice && <Alert tone="success" className="mb-4">{excel.notice}</Alert>}
      {excel.error && <Alert className="mb-4">{excel.error}</Alert>}

      {!rangeError && (report.error ? (
        <LoadError message={report.error} onRetry={report.reload} />
      ) : !data ? null : tab === 'employees' ? (
        <EmployeeReport data={data} scope={scope} />
      ) : tab === 'departments' ? (
        <DepartmentReport data={data} scope={scope} />
      ) : (
        <AttendanceReport data={data} scope={scope} />
      ))}
    </>
  )
}

function QuickPick({ active, onClick, children }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={[
        'h-11 rounded-control border px-3 text-[13px] transition-colors sm:h-9',
        active ? 'border-primary bg-primary-tint font-medium text-primary' : 'border-line-strong bg-surface text-ink hover:bg-page',
      ].join(' ')}
    >
      {children}
    </button>
  )
}

// ---------------------------------------------------------------- attendance report

const rate = (value) => (value == null ? '—' : `${value.toFixed(1)}%`)
const leaveDays = (n) => (Number.isInteger(n) ? n : n.toFixed(1))

function AttendanceReport({ data, scope }) {
  const s = data.summary

  return (
    <div className="space-y-4">
      <p className="text-[13px] text-ink-secondary">
        {scope} · {formatDate(data.start)} – {formatDate(data.end)}
        {wholeMonth(data.start, data.end) && ` (${monthName(data.start.slice(0, 7))})`}
        {' · '}{data.working_days} working day{data.working_days === 1 ? '' : 's'} so far · {s.employees} employee{s.employees === 1 ? '' : 's'}
      </p>

      <StatStrip
        stats={[
          { label: 'Avg attendance', value: rate(s.attendance_rate), note: `${s.present} present · ${s.absent} absent days` },
          { label: 'Late arrivals', value: s.late, noteTone: s.late ? 'warning' : 'muted', note: `${s.early_departure} early departure${s.early_departure === 1 ? '' : 's'}` },
          { label: 'Missing check-outs', value: s.missing_checkout },
          { label: 'Absent days', value: s.absent, noteTone: s.absent ? 'error' : 'muted', note: `${leaveDays(s.leave)} leave day${s.leave === 1 ? '' : 's'} not counted` },
        ]}
      />

      <section className="rounded-panel border border-line bg-surface">
        <div className="flex flex-wrap items-baseline justify-between gap-2 px-5 py-4">
          <h2 className="text-[15px] font-semibold">By department</h2>
          <span className="text-[13px] text-ink-secondary">
            Attendance = present ÷ (present + absent). Leave and holidays are not counted.
          </span>
        </div>
        {data.departments.length === 0 ? (
          <EmptyState icon={BarChart3} title="No employees in this range">
            Employees appear from their joining date.
          </EmptyState>
        ) : (
          <div className="relative overflow-x-auto">
            <table className="w-full min-w-200 text-[13px]">
              <thead className="bg-page">
                <tr className="border-y border-line">
                  <th className={th}>Department</th>
                  <th className={th}>Employees</th>
                  <th className={th}>Avg attendance</th>
                  <th className={th}>Present</th>
                  <th className={th}>Absent</th>
                  <th className={th}>Late</th>
                  <th className={th}>Early departure</th>
                  <th className={th}>Missing check-out</th>
                  <th className={th}>Leave</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {data.departments.map((d) => (
                  <tr key={d.department_id} className="h-11">
                    <td className="px-4 py-2.5 text-sm font-medium whitespace-nowrap">{d.department}</td>
                    <td className={td}>{d.employees}</td>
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
                    <td className={td}>{d.early_departure}</td>
                    <td className={td}>{d.missing_checkout}</td>
                    <td className={td}>{leaveDays(d.leave)}</td>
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
