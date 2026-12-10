import { Building2, CalendarDays, Mail } from 'lucide-react'
import { formatDate } from '../../utils/format'
import Avatar from '../common/Avatar'
import { StatusBadge } from '../common/Badge'

/**
 * Employee Details profile card (Admin / HR):
 * avatar + name | joining date | department | email | action buttons (stacked).
 * On small screens the columns stack.
 */
export default function EmployeeHeader({ employee, actions }) {
  return (
    <section className="flex flex-col gap-5 rounded-panel border border-line bg-surface p-5 sm:p-6 xl:flex-row xl:items-center">
      <div className="flex min-w-0 items-center gap-4 xl:w-80 xl:shrink-0">
        <Avatar name={employee.full_name} size="xl" tone="primary" />
        <div className="min-w-0">
          <h2 className="truncate text-xl font-semibold">{employee.full_name}</h2>
          <p className="mt-0.5 text-ink-secondary">
            {employee.employee_code} · {employee.designation}
          </p>
          <div className="mt-2">
            <StatusBadge status={employee.employment_status} />
          </div>
        </div>
      </div>

      <dl className="grid grid-cols-1 min-w-0 flex-1 gap-4 sm:grid-cols-3 xl:gap-0">
        <Fact icon={CalendarDays} label="Joining date" value={formatDate(employee.joining_date)} />
        <Fact icon={Building2} label="Department" value={employee.department.name} />
        <Fact icon={Mail} label="Email" value={employee.email} breakAll />
      </dl>

      {actions && <div className="flex flex-wrap gap-2 xl:w-48 xl:shrink-0 xl:flex-col">{actions}</div>}
    </section>
  )
}

function Fact({ icon: Icon, label, value, breakAll = false }) {
  return (
    <div className="flex min-w-0 gap-3 xl:border-l xl:border-line xl:px-5">
      <Icon size={18} className="mt-0.5 shrink-0 text-ink-secondary" aria-hidden="true" />
      <div className="min-w-0">
        <dt className="text-[13px] text-ink-secondary">{label}</dt>
        <dd className={`mt-0.5 font-medium ${breakAll ? 'break-all' : ''}`}>{value}</dd>
      </div>
    </div>
  )
}
