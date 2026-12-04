import { CalendarDays, Clock, User } from 'lucide-react'
import { Link } from 'react-router'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import PageHeader from '../components/common/PageHeader'
import Panel from '../components/common/Panel'
import StatStrip from '../components/common/StatStrip'
import { AccountPanel, JobDetailsPanel, ProfileHeader } from '../components/employees/ProfilePanels'
import { usePageTitle } from '../components/layout/PageTitle'
import useApi from '../hooks/useApi'
import { getEmployeeDashboard } from '../services/dashboardService'
import { ROLE_LABELS, STATUS_BY_VALUE, TYPE_BY_VALUE } from '../utils/constants'
import { formatDate, formatLongDate } from '../utils/format'

export default function EmployeeDashboard() {
  usePageTitle('My Dashboard')
  const { data, loading, error, reload } = useApi(getEmployeeDashboard)

  if (loading) return <FullPageSpinner />
  if (error) return <LoadError message={error} onRetry={reload} />

  const { greeting_name: name, profile } = data

  return (
    <>
      <PageHeader title={`Hello, ${name}`} subtitle={formatLongDate()} />
      <div className="space-y-6">
        <ProfileHeader employee={profile} />

        <StatStrip
          compact
          stats={[
            { label: 'Employee ID', value: profile.employee_code },
            { label: 'Joined', value: formatDate(profile.joining_date), note: tenure(profile.joining_date) },
            { label: 'Status', value: STATUS_BY_VALUE[profile.employment_status]?.label, note: TYPE_BY_VALUE[profile.employment_type]?.label },
            { label: 'Access', value: ROLE_LABELS[profile.account.role], note: profile.department.name },
          ]}
        />

        <div className="grid gap-6 lg:grid-cols-2">
          <JobDetailsPanel employee={profile} subtitle="Managed by HR. Ask HR if something is wrong." />
          <div className="space-y-6">
            <AccountPanel employee={profile} />
            <Panel title="Coming soon">
              <ul className="space-y-3 text-[13px] text-ink-secondary">
                <ComingItem icon={Clock} text="Check in and out, and see your attendance." />
                <ComingItem icon={CalendarDays} text="Apply for leave and track your balance." />
              </ul>
              <Link to="/me/profile" className="mt-4 inline-flex items-center gap-1.5 text-[13px] font-medium text-primary hover:underline">
                <User size={14} aria-hidden="true" /> View my full profile
              </Link>
            </Panel>
          </div>
        </div>
      </div>
    </>
  )
}

function ComingItem({ icon: Icon, text }) {
  return (
    <li className="flex items-center gap-2.5">
      <Icon size={16} className="text-muted" aria-hidden="true" />
      {text}
    </li>
  )
}

/** "2 years, 5 months" since joining (or "Starts on …" for a future date) */
function tenure(joiningIso) {
  const [y, m, d] = joiningIso.split('-').map(Number)
  const joined = new Date(y, m - 1, d)
  const now = new Date()
  if (joined > now) return `Starts ${formatDate(joiningIso)}`
  let months = (now.getFullYear() - y) * 12 + (now.getMonth() - (m - 1))
  if (now.getDate() < d) months -= 1
  const years = Math.floor(months / 12)
  const rest = months % 12
  const parts = []
  if (years) parts.push(`${years} year${years === 1 ? '' : 's'}`)
  if (rest) parts.push(`${rest} month${rest === 1 ? '' : 's'}`)
  return parts.length ? parts.join(', ') : 'Joined this month'
}
