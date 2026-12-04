import { KeyRound, Pencil, UserCheck, UserX } from 'lucide-react'
import { useState } from 'react'
import { useLocation, useParams } from 'react-router'
import Alert from '../components/common/Alert'
import Button from '../components/common/Button'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import {
  AccountPanel,
  JobDetailsPanel,
  PersonalInfoPanel,
  ProfileHeader,
} from '../components/employees/ProfilePanels'
import ResetPasswordDialog from '../components/employees/ResetPasswordDialog'
import StatusChangeDialog from '../components/employees/StatusChangeDialog'
import { usePageTitle } from '../components/layout/PageTitle'
import { useAuth } from '../context/AuthContext'
import useApi from '../hooks/useApi'
import { getEmployee } from '../services/employeeService'

export default function EmployeeDetails() {
  const { id } = useParams()
  const employeeId = Number(id)
  const location = useLocation()
  const { user } = useAuth()
  const { data: employee, loading, error, reload, setData } = useApi(() => getEmployee(employeeId), [employeeId])
  const [statusDialogOpen, setStatusDialogOpen] = useState(false)
  const [resetOpen, setResetOpen] = useState(false)
  const [notice, setNotice] = useState(location.state?.saved ? 'Changes saved.' : '')

  usePageTitle([{ label: 'Employees', to: '/employees' }, { label: employee?.full_name ?? 'Employee' }])

  if (loading && !employee) return <FullPageSpinner />
  if (error) return <LoadError message={error} onRetry={reload} />

  const isSelf = employee.account.id === user.id
  const isInactive = employee.employment_status === 'inactive'

  return (
    <div className="space-y-6">
      {notice && <Alert tone="success">{notice}</Alert>}

      <ProfileHeader
        employee={employee}
        actions={
          <>
            <Button variant="secondary" icon={Pencil} to={`/employees/${employeeId}/edit`}>Edit</Button>
            {!isSelf && !isInactive && (
              <Button variant="secondary" icon={KeyRound} onClick={() => setResetOpen(true)}>Reset password</Button>
            )}
            {!isSelf && (
              <Button
                variant={isInactive ? 'primary' : 'dangerOutline'}
                icon={isInactive ? UserCheck : UserX}
                onClick={() => setStatusDialogOpen(true)}
              >
                {isInactive ? 'Reactivate' : 'Deactivate'}
              </Button>
            )}
          </>
        }
      />

      <div className="grid gap-6 lg:grid-cols-2">
        <PersonalInfoPanel employee={employee} />
        <JobDetailsPanel employee={employee} linkManager />
        <AccountPanel employee={employee} />
      </div>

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
