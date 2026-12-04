import { Check } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import Button from '../components/common/Button'
import FullPageSpinner from '../components/common/FullPageSpinner'
import PageHeader from '../components/common/PageHeader'
import EmployeeForm from '../components/employees/EmployeeForm'
import { usePageTitle } from '../components/layout/PageTitle'
import useApi from '../hooks/useApi'
import { createEmployee, getNextEmployeeCode } from '../services/employeeService'
import { EMPTY_EMPLOYEE } from '../utils/employeeValidation'
import { todayIso } from '../utils/format'

export default function AddEmployee() {
  usePageTitle([{ label: 'Employees', to: '/employees' }, { label: 'Add employee' }])
  const navigate = useNavigate()
  const [created, setCreated] = useState(null)
  const [formKey, setFormKey] = useState(0)

  // Suggested next ID (e.g. EMP-0111). If it fails, the form still works with an empty ID.
  const nextCode = useApi(() => getNextEmployeeCode().catch(() => ''), [formKey])

  if (created) {
    return (
      <SuccessCard
        employee={created}
        onBack={() => navigate('/employees')}
        onAddAnother={() => {
          setCreated(null)
          setFormKey((k) => k + 1) // fresh, empty form with a new suggested ID
        }}
      />
    )
  }

  return (
    <>
      <PageHeader
        title="Add employee"
        subtitle="Fields marked * are required. Everything else can be added later from the profile."
      />
      {nextCode.loading ? (
        <FullPageSpinner />
      ) : (
        <EmployeeForm
          key={formKey}
          mode="create"
          initialValues={{ ...EMPTY_EMPLOYEE, employee_code: nextCode.data || '', joining_date: todayIso() }}
          codeHint={nextCode.data ? 'Suggested next ID. You can change it.' : undefined}
          submitLabel="Save employee"
          onCancel={() => navigate('/employees')}
          onSubmit={async (payload) => setCreated(await createEmployee(payload))}
        />
      )}
    </>
  )
}

function SuccessCard({ employee, onBack, onAddAnother }) {
  return (
    <div className="max-w-215 rounded-panel border border-line bg-surface px-6 py-12 text-center" role="status">
      <span className="mx-auto flex size-12 items-center justify-center rounded-full bg-success-tint text-success">
        <Check size={22} aria-hidden="true" />
      </span>
      <h1 className="mt-4 text-[22px] font-semibold">{employee.full_name} was added</h1>
      <p className="mx-auto mt-2 max-w-md text-ink-secondary">
        Employee ID {employee.employee_code} · {employee.department.name}. They can sign in with{' '}
        <span className="font-medium text-ink">{employee.account.email}</span> and the temporary password you set,
        then choose their own password.
      </p>
      <div className="mt-6 flex justify-center gap-2">
        <Button variant="secondary" onClick={onBack}>Back to employees</Button>
        <Button onClick={onAddAnother}>Add another</Button>
      </div>
    </div>
  )
}
