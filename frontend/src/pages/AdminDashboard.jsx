import { Building2, UserPlus, Users } from 'lucide-react'
import { Link } from 'react-router'
import Avatar from '../components/common/Avatar'
import BarList from '../components/common/BarList'
import Button from '../components/common/Button'
import { StatusBadge } from '../components/common/Badge'
import EmptyState from '../components/common/EmptyState'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import PageHeader from '../components/common/PageHeader'
import Panel from '../components/common/Panel'
import StatStrip from '../components/common/StatStrip'
import { usePageTitle } from '../components/layout/PageTitle'
import { useAuth } from '../context/AuthContext'
import useApi from '../hooks/useApi'
import { getAdminDashboard } from '../services/dashboardService'
import { EMPLOYMENT_STATUS } from '../utils/constants'
import { formatDate, formatLongDate, greeting, percent } from '../utils/format'

export default function AdminDashboard() {
  usePageTitle('Overview')
  const { user } = useAuth()
  const { data, loading, error, reload } = useApi(getAdminDashboard)

  const firstName = user?.employee?.first_name
  const title = firstName ? `Welcome back, ${firstName}` : greeting()

  return (
    <>
      <PageHeader
        title={title}
        subtitle={`${formatLongDate()} · Here is the workforce at a glance.`}
        actions={<Button to="/employees/new" icon={UserPlus}>Add employee</Button>}
      />
      {loading && !data ? (
        <FullPageSpinner />
      ) : error ? (
        <LoadError message={error} onRetry={reload} />
      ) : (
        <DashboardBody data={data} />
      )}
    </>
  )
}

function DashboardBody({ data }) {
  const { stats, departments, recent_employees: recent } = data

  const statCards = [
    {
      label: 'Total employees',
      value: stats.total_employees,
      note: `+${stats.joined_this_month} joined this month`,
      noteTone: stats.joined_this_month ? 'success' : 'muted',
    },
    {
      label: 'Active',
      value: stats.active_employees,
      note: `${percent(stats.active_employees, stats.total_employees)} of workforce`,
      noteTone: 'success',
    },
    {
      label: 'Inactive',
      value: stats.inactive_employees,
      note: stats.inactive_employees ? 'Deactivated accounts' : 'No deactivated accounts',
      noteTone: 'muted',
    },
    {
      label: 'Departments',
      value: stats.department_count,
      note: 'Active departments',
      noteTone: 'muted',
    },
  ]

  if (stats.total_employees === 0) {
    return (
      <div className="space-y-6">
        <StatStrip stats={statCards} />
        <Panel>
          <EmptyState
            icon={Users}
            title="No employees yet"
            action={
              stats.department_count === 0 ? (
                <Button to="/departments" icon={Building2}>Add a department first</Button>
              ) : (
                <Button to="/employees/new" icon={UserPlus}>Add your first employee</Button>
              )
            }
          >
            {stats.department_count === 0
              ? 'Every employee belongs to a department. Create your departments, then add employees.'
              : 'Add employees to see your workforce overview here.'}
          </EmptyState>
        </Panel>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <StatStrip stats={statCards} />

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_380px]">
        <div className="space-y-6">
          <Panel title="Employee overview" subtitle="Everyone on record, by employment status">
            <StatusBreakdown byStatus={stats.by_status} total={stats.total_employees} />
          </Panel>

          <Panel
            title="Recently added employees"
            action={<Link to="/employees" className="text-[13px] font-medium text-primary hover:underline">View all</Link>}
            bodyClassName=""
          >
            <ul className="divide-y divide-line">
              {recent.map((employee) => (
                <li key={employee.id}>
                  <Link to={`/employees/${employee.id}`} className="flex items-center gap-3 px-5 py-3 hover:bg-page">
                    <Avatar name={employee.full_name} />
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-medium">{employee.full_name}</p>
                      <p className="truncate text-[13px] text-ink-secondary">
                        {employee.designation} · {employee.department_name}
                      </p>
                    </div>
                    <span className="hidden text-[13px] text-ink-secondary sm:block">
                      Joined {formatDate(employee.joining_date)}
                    </span>
                    <StatusBadge status={employee.employment_status} />
                  </Link>
                </li>
              ))}
            </ul>
          </Panel>
        </div>

        <div className="space-y-6">
          <Panel title="Quick actions" bodyClassName="p-3">
            <QuickAction to="/employees/new" icon={UserPlus} label="Add employee" hint="Creates their login too" />
            <QuickAction to="/employees" icon={Users} label="View employees" hint="Search, filter and edit" />
            <QuickAction to="/departments" icon={Building2} label="Manage departments" hint="Add and review departments" />
          </Panel>

          <Panel title="Employees by department">
            <BarList
              items={departments.map((d) => ({ key: d.id, label: d.name, value: d.employee_count }))}
              emptyText="No departments yet."
            />
          </Panel>
        </div>
      </div>
    </div>
  )
}

function StatusBreakdown({ byStatus, total }) {
  return (
    <div>
      {/* Single stacked bar */}
      <div className="flex h-2.5 overflow-hidden rounded-full bg-neutral-tint" aria-hidden="true">
        {EMPLOYMENT_STATUS.map((status) => (
          <span
            key={status.value}
            className={SEGMENT_COLORS[status.tone]}
            style={{ width: `${((byStatus[status.value] || 0) / total) * 100}%` }}
          />
        ))}
      </div>
      <dl className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
        {EMPLOYMENT_STATUS.map((status) => (
          <div key={status.value}>
            <dt className="flex items-center gap-2 text-[13px] text-ink-secondary">
              <span className={`size-2 rounded-full ${SEGMENT_COLORS[status.tone]}`} aria-hidden="true" />
              {status.label}
            </dt>
            <dd className="tabular mt-1 text-xl font-semibold">
              {byStatus[status.value] || 0}
              <span className="ml-1.5 text-xs font-normal text-muted">{percent(byStatus[status.value] || 0, total)}</span>
            </dd>
          </div>
        ))}
      </dl>
    </div>
  )
}

const SEGMENT_COLORS = {
  success: 'bg-success',
  warning: 'bg-warning',
  error: 'bg-error',
  neutral: 'bg-muted',
}

function QuickAction({ to, icon: Icon, label, hint }) {
  return (
    <Link to={to} className="flex items-center gap-3 rounded-control px-2 py-2.5 hover:bg-page">
      <span className="flex size-8 items-center justify-center rounded-control bg-primary-tint text-primary">
        <Icon size={16} aria-hidden="true" />
      </span>
      <span>
        <span className="block font-medium">{label}</span>
        <span className="block text-[13px] text-ink-secondary">{hint}</span>
      </span>
    </Link>
  )
}
