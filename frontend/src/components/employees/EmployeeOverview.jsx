import { BriefcaseBusiness, CalendarDays, ChevronRight, FileSpreadsheet, Plane, ShieldCheck, UserRound, Zap } from 'lucide-react'
import { Link } from 'react-router'
import useApi from '../../hooks/useApi'
import useExcelDownload from '../../hooks/useExcelDownload'
import { exportEmployeeMonthExcel, getEmployeeMonth } from '../../services/attendanceService'
import { monthName } from '../../utils/attendance'
import { GENDER_BY_VALUE, TYPE_BY_VALUE } from '../../utils/constants'
import { formatDate } from '../../utils/format'
import Alert from '../common/Alert'
import { StatusBadge } from '../common/Badge'
import Button from '../common/Button'
import AttendanceSummaryCard from './AttendanceSummaryCard'

/**
 * Employee Details > Overview tab.
 * Left: personal and employment details. Right: this month's attendance,
 * Excel export and quick links to the other tabs.
 */
export default function EmployeeOverview({ employee, openTab }) {
  const manager = employee.manager
  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
      <div className="space-y-6">
        <DetailsCard
          icon={UserRound}
          title="Personal information"
          rows={[
            ['Full name', employee.full_name],
            ['Date of birth', employee.date_of_birth && formatDate(employee.date_of_birth)],
            ['Gender', GENDER_BY_VALUE[employee.gender]?.label],
            ['Email', employee.email],
            ['Phone', employee.phone],
            ['Address', employee.address],
          ]}
        />
        <DetailsCard
          icon={BriefcaseBusiness}
          title="Employment information"
          rows={[
            ['Employee code', employee.employee_code],
            ['Joining date', formatDate(employee.joining_date)],
            ['Department', employee.department.name],
            ['Designation', employee.designation_level ? `${employee.designation} · ${employee.designation_level}` : employee.designation],
            ['Employment status', <StatusBadge key="status" status={employee.employment_status} />],
            ['Employment type', TYPE_BY_VALUE[employee.employment_type]?.label],
            ['Reporting manager', manager && (
              <Link key="manager" to={`/employees/${manager.id}`} className="text-primary hover:underline">{manager.full_name}</Link>
            )],
          ]}
        />
      </div>

      <div className="space-y-4">
        <MonthAtAGlance employee={employee} />
        <QuickActions openTab={openTab} />
      </div>
    </div>
  )
}

// ---------------------------------------------------------------- details

function CardTitle({ icon: Icon, children }) {
  return (
    <h3 className="flex items-center gap-2.5 text-[15px] font-semibold">
      <Icon size={18} className="text-ink-secondary" aria-hidden="true" />
      {children}
    </h3>
  )
}

/** Label | value in two columns (label left, value next to it). rows = [[label, value]] */
function DetailsCard({ icon, title, rows }) {
  return (
    <section className="rounded-panel border border-line bg-surface p-5">
      <CardTitle icon={icon}>{title}</CardTitle>
      <dl className="mt-4 grid gap-x-6 gap-y-3 sm:grid-cols-[11rem_minmax(0,1fr)]">
        {rows.map(([label, value]) => (
          <div key={label} className="contents">
            <dt className="text-ink-secondary">{label}</dt>
            <dd className="-mt-2 break-words sm:mt-0">{value || <span className="text-muted">Not added</span>}</dd>
          </div>
        ))}
      </dl>
    </section>
  )
}

// ---------------------------------------------------------------- this month

/** This month's numbers from GET /attendance/employees/{id} (no month = this month). */
function MonthAtAGlance({ employee }) {
  const month = useApi(() => getEmployeeMonth(employee.id), [employee.id])
  const excel = useExcelDownload()
  const data = month.data

  return (
    <>
      <AttendanceSummaryCard month={month} />

      <Button
        variant="secondary"
        icon={FileSpreadsheet}
        className="w-full"
        loading={excel.busy}
        disabled={!data}
        onClick={() => excel.run(() => exportEmployeeMonthExcel(employee.id, data.month))}
      >
        Export attendance Excel{data && ` · ${monthName(data.month)}`}
      </Button>
      {excel.notice && <Alert tone="success">{excel.notice}</Alert>}
      {excel.error && <Alert>{excel.error}</Alert>}
    </>
  )
}

// ---------------------------------------------------------------- quick actions

function QuickActions({ openTab }) {
  const items = [
    { label: 'View daily attendance', icon: CalendarDays, tab: 'attendance' },
    { label: 'View leave balance and history', icon: Plane, tab: 'leave' },
    { label: 'Manage account and password', icon: ShieldCheck, tab: 'account' },
  ]
  return (
    <section className="rounded-panel border border-line bg-surface p-5">
      <CardTitle icon={Zap}>Quick actions</CardTitle>
      <ul className="mt-3 divide-y divide-line">
        {items.map(({ label, icon: Icon, tab }) => (
          <li key={tab}>
            <button
              type="button"
              onClick={() => openTab(tab)}
              className="flex w-full items-center gap-3 rounded-control py-3 text-left hover:text-primary focus-visible:outline-2 focus-visible:outline-primary"
            >
              <Icon size={16} className="text-ink-secondary" aria-hidden="true" />
              <span className="flex-1">{label}</span>
              <ChevronRight size={16} className="text-muted" aria-hidden="true" />
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}
