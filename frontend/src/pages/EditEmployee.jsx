import { useNavigate, useParams } from 'react-router'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import PageHeader from '../components/common/PageHeader'
import EmployeeForm from '../components/employees/EmployeeForm'
import { usePageTitle } from '../components/layout/PageTitle'
import { useAuth } from '../context/AuthContext'
import useApi from '../hooks/useApi'
import { getEmployee, updateEmployee } from '../services/employeeService'
import { toFormValues } from '../utils/employeeValidation'

export default function EditEmployee() {
  const { id } = useParams()
  const employeeId = Number(id)
  const navigate = useNavigate()
  const { user, refreshUser } = useAuth()
  const { data: employee, loading, error, reload } = useApi(() => getEmployee(employeeId), [employeeId])

  usePageTitle([
    { label: 'Employees', to: '/employees' },
    ...(employee ? [{ label: employee.full_name, to: `/employees/${employeeId}` }] : []),
    { label: 'Edit' },
  ])

  if (loading) return <FullPageSpinner />
  if (error) return <LoadError message={error} onRetry={reload} />

  return (
    <>
      <PageHeader
        title={`Edit ${employee.full_name}`}
        subtitle="Changes apply as soon as you save. Login email and password are not changed here."
      />
      <EmployeeForm
        mode="edit"
        employeeId={employeeId}
        initialValues={toFormValues(employee)}
        submitLabel="Save changes"
        onCancel={() => navigate(`/employees/${employeeId}`)}
        onSubmit={async (payload) => {
          await updateEmployee(employeeId, payload)
          // Editing your own record can change what the header shows
          if (employee.account.id === user.id) await refreshUser()
          navigate(`/employees/${employeeId}`, { state: { saved: true } })
        }}
      />
    </>
  )
}
