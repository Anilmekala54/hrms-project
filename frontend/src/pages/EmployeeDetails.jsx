import { ArrowLeft, CalendarDays, KeyRound, Pencil, Plane, ShieldCheck, UserCheck, UserRound, UserX } from 'lucide-react'
import { useState } from 'react'
import { Link, useLocation, useParams, useSearchParams } from 'react-router'
import Alert from '../components/common/Alert'
import Button from '../components/common/Button'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import Tabs from '../components/common/Tabs'
import AccountActionsPanel from '../components/employees/AccountActionsPanel'
import EmployeeAttendanceTab from '../components/employees/EmployeeAttendanceTab'
import EmployeeHeader from '../components/employees/EmployeeHeader'
import EmployeeLeaveTab from '../components/employees/EmployeeLeaveTab'
import EmployeeOverview from '../components/employees/EmployeeOverview'
import { AccountPanel } from '../components/employees/ProfilePanels'
import ResetPasswordDialog from '../components/employees/ResetPasswordDialog'
import StatusChangeDialog from '../components/employees/StatusChangeDialog'
import { usePageTitle } from '../components/layout/PageTitle'
import { useAuth } from '../context/useAuth'
import useApi from '../hooks/useApi'
import { getEmployee } from '../services/employeeService'

const TABS = [
  { value: 'overview', label: 'Overview', icon: UserRound },
  { value: 'attendance', label: 'Attendance', icon: CalendarDays },
  { value: 'leave', label: 'Leave', icon: Plane },
  { value: 'account', label: 'Account details', icon: ShieldCheck },
]

/**
 * Admin / HR view of one employee.
 * The open tab (and month) live in the URL (?tab=attendance&month=2026-11),
 * so a refresh or a shared link keeps them.
 */
export default function EmployeeDetails() {
  const { id } = useParams()
  const employeeId = Number(id)
  const location = useLocation()
  const { user } = useAuth()
  const [params, setParams] = useSearchParams()
  const tab = TABS.some((t) => t.value === params.get('tab')) ? params.get('tab') : 'overview'
  const { data: employee, loading, error, reload, setData } = useApi(() => getEmployee(employeeId), [employeeId])
  const [statusDialogOpen, setStatusDialogOpen] = useState(false)
  const [resetOpen, setResetOpen] = useState(false)
  const [notice, setNotice] = useState(location.state?.saved ? 'Changes saved.' : '')

  usePageTitle([{ label: 'Employees', to: '/employees' }, { label: employee?.full_name ?? 'Employee' }])

  if (loading && !employee) return <FullPageSpinner />
  if (error) return <LoadError message={error} onRetry={reload} />

  const isSelf = employee.account.id === user.id
  const isInactive = employee.employment_status === 'inactive'
  const openTab = (value) => setParams(value === 'overview' ? {} : { tab: value }, { replace: true })

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Link
          to="/employees"
          aria-label="Back to employees"
          className="rounded-control p-1.5 text-ink-secondary hover:bg-surface hover:text-ink focus-visible:outline-2 focus-visible:outline-primary"
        >
          <ArrowLeft size={20} />
        </Link>
        <h1 className="text-xl font-semibold">Employee details</h1>
      </div>

      {notice && <Alert tone="success">{notice}</Alert>}

      <EmployeeHeader
        employee={employee}
        actions={
          <>
            <Button variant="secondary" icon={Pencil} to={`/employees/${employeeId}/edit`} className="xl:w-full">
              Edit employee
            </Button>
            {!isSelf && !isInactive && (
              <Button variant="secondary" icon={KeyRound} onClick={() => setResetOpen(true)} className="xl:w-full">
                Reset password
              </Button>
            )}
            {!isSelf && (
              <Button
                variant={isInactive ? 'primary' : 'dangerOutline'}
                icon={isInactive ? UserCheck : UserX}
                onClick={() => setStatusDialogOpen(true)}
                className="xl:w-full"
              >
                {isInactive ? 'Reactivate' : 'Deactivate'}
              </Button>
            )}
          </>
        }
      />

      <div className="rounded-panel border border-line bg-surface px-5 pt-3.5">
        <Tabs tabs={TABS} value={tab} onChange={openTab} label="Employee sections" className="flex-wrap gap-y-2" line={false} />
      </div>

      {tab === 'overview' && <EmployeeOverview employee={employee} openTab={openTab} />}

      {tab === 'attendance' && (
        <EmployeeAttendanceTab
          employee={employee}
          month={params.get('month') || ''}
          onMonthChange={(m) => setParams(m ? { tab: 'attendance', month: m } : { tab: 'attendance' }, { replace: true })}
        />
      )}

      {tab === 'leave' && (
        <EmployeeLeaveTab
          employee={employee}
          year={params.get('year') || ''}
          onYearChange={(y) => setParams(y ? { tab: 'leave', year: y } : { tab: 'leave' }, { replace: true })}
        />
      )}

      {tab === 'account' && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <AccountPanel employee={employee} />
          <AccountActionsPanel
            employee={employee}
            isSelf={isSelf}
            onResetPassword={() => setResetOpen(true)}
            onChangeStatus={() => setStatusDialogOpen(true)}
          />
        </div>
      )}

      {resetOpen && (
        <ResetPasswordDialog
          employee={employee}
          onClose={() => setResetOpen(false)}
          onReset={(updated) => {
            setData(updated)
            setNotice(`Password reset. ${updated.full_name} was signed out and must choose a new password at next sign-in.`)
          }}
        />
      )}

      <StatusChangeDialog
        employee={statusDialogOpen ? employee : null}
        onClose={() => setStatusDialogOpen(false)}
        onChanged={(updated) => {
          setData(updated)
          setNotice(updated.employment_status === 'inactive'
            ? `${updated.full_name} was deactivated and can no longer sign in.`
            : `${updated.full_name} was reactivated.`)
        }}
      />
    </div>
  )
}
