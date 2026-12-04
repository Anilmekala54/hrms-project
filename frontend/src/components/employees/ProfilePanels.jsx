import { Link } from 'react-router'
import { GENDER_BY_VALUE, ROLE_LABELS, TYPE_BY_VALUE } from '../../utils/constants'
import { formatDate, formatDateTime } from '../../utils/format'
import Avatar from '../common/Avatar'
import Badge, { StatusBadge } from '../common/Badge'
import InfoList from '../common/InfoList'
import Panel from '../common/Panel'

/** Shared by Employee details (admin), My Dashboard and My Profile. */

export function ProfileHeader({ employee, actions }) {
  return (
    <section className="flex flex-col gap-4 rounded-panel border border-line bg-surface p-5 sm:flex-row sm:items-center sm:p-6">
      <Avatar name={employee.full_name} size="lg" tone="primary" />
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="text-lg font-semibold">{employee.full_name}</h2>
          <StatusBadge status={employee.employment_status} />
        </div>
        <p className="mt-0.5 text-ink-secondary">
          {employee.designation} · {employee.department.name} · {employee.employee_code}
        </p>
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </section>
  )
}

export function PersonalInfoPanel({ employee, subtitle, action }) {
  return (
    <Panel title="Personal information" subtitle={subtitle} action={action}>
      <InfoList
        rows={[
          { label: 'Work email', value: employee.email },
          { label: 'Phone', value: employee.phone },
          { label: 'Date of birth', value: employee.date_of_birth && formatDate(employee.date_of_birth) },
          { label: 'Gender', value: GENDER_BY_VALUE[employee.gender]?.label },
          { label: 'Address', value: employee.address },
        ]}
      />
    </Panel>
  )
}

export function JobDetailsPanel({ employee, subtitle, linkManager = false }) {
  const manager = employee.manager
  return (
    <Panel title="Job details" subtitle={subtitle}>
      <InfoList
        rows={[
          { label: 'Employee ID', value: employee.employee_code },
          { label: 'Department', value: employee.department.name },
          {
            label: 'Designation',
            value: employee.designation_level ? `${employee.designation} · ${employee.designation_level}` : employee.designation,
          },
          {
            label: 'Reporting manager',
            value: manager && (linkManager
              ? <Link to={`/employees/${manager.id}`} className="text-primary hover:underline">{manager.full_name}</Link>
              : manager.full_name),
          },
          { label: 'Joined', value: formatDate(employee.joining_date) },
          { label: 'Employment type', value: TYPE_BY_VALUE[employee.employment_type]?.label },
        ]}
      />
    </Panel>
  )
}

export function AccountPanel({ employee }) {
  const account = employee.account
  return (
    <Panel title="Account" subtitle="How they sign in to the HRMS.">
      <InfoList
        rows={[
          { label: 'Login email', value: account.email },
          { label: 'Role', value: ROLE_LABELS[account.role] },
          {
            label: 'Sign-in access',
            value: account.is_active ? <Badge tone="success">Enabled</Badge> : <Badge tone="error">Disabled</Badge>,
          },
          {
            label: 'Password',
            value: account.must_change_password
              ? <Badge tone="warning">Temporary · change at next sign-in</Badge>
              : 'Set by the user',
          },
          { label: 'Last sign-in', value: formatDateTime(account.last_login_at) },
        ]}
      />
    </Panel>
  )
}
