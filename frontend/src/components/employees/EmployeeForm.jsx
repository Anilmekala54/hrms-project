import { useRef, useState } from 'react'
import { useAuth } from '../../context/AuthContext'
import useApi from '../../hooks/useApi'
import { listDepartments } from '../../services/departmentService'
import { listDesignations } from '../../services/designationService'
import { listEmployees } from '../../services/employeeService'
import { EMPLOYMENT_STATUS, EMPLOYMENT_TYPES, GENDERS, ROLES } from '../../utils/constants'
import {
  FIELD_LABELS,
  generatePassword,
  toEmployeePayload,
  validateEmployee,
} from '../../utils/employeeValidation'
import { parseApiError } from '../../utils/errors'
import Alert from '../common/Alert'
import Button from '../common/Button'
import { SelectInput, TextArea, TextInput } from '../common/FormControls'
import PasswordInput, { GenerateButton } from '../common/PasswordInput'

/**
 * Add / edit employee form.
 *   mode: 'create' | 'edit'
 *   onSubmit(payload) must return a promise; API errors are shown on the form.
 */
export default function EmployeeForm({ mode, initialValues, employeeId, codeHint, onSubmit, onCancel, submitLabel }) {
  const isCreate = mode === 'create'
  const { user } = useAuth()
  const [values, setValues] = useState(initialValues)
  const [errors, setErrors] = useState({})
  const [banner, setBanner] = useState(null) // { title, items }
  const [submitting, setSubmitting] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const bannerRef = useRef(null)

  const departments = useApi(listDepartments)
  // All designations once; the dropdown shows those of the chosen department
  const designations = useApi(listDesignations)
  // Managers: current employees (not inactive), excluding the person being edited.
  // The API returns up to 100 per page, which is enough for v1.
  const managers = useApi(() => listEmployees({ page_size: 100 }))

  const departmentOptions = (departments.data ?? [])
    .filter((d) => d.is_active || String(d.id) === values.department_id)
    .map((d) => ({ value: String(d.id), label: d.name }))
  // Active designations of the selected department (plus the current one when editing,
  // even if it has since been deactivated, so the form still shows it)
  const designationOptions = (designations.data ?? [])
    .filter((d) => String(d.department.id) === values.department_id)
    .filter((d) => d.is_active || String(d.id) === initialValues.designation_id)
    .map((d) => ({ value: String(d.id), label: d.level ? `${d.title} (${d.level})` : d.title }))
  const managerOptions = (managers.data?.items ?? [])
    .filter((m) => m.id !== employeeId && (m.employment_status !== 'inactive' || String(m.id) === values.manager_id))
    .map((m) => ({ value: String(m.id), label: `${m.full_name} · ${m.employee_code}` }))
  // Only admins may grant the admin role (the API enforces this too)
  const roleOptions = [
    { value: ROLES.EMPLOYEE, label: 'Employee' },
    { value: ROLES.HR, label: 'HR' },
    ...(user?.role === ROLES.ADMIN || values.role === ROLES.ADMIN ? [{ value: ROLES.ADMIN, label: 'Admin' }] : []),
  ]

  const set = (field) => (event) => {
    const value = event.target.value
    setValues((v) => {
      const next = { ...v, [field]: value }
      // A designation belongs to one department: clear it when the department changes
      if (field === 'department_id' && v.department_id !== value) next.designation_id = ''
      return next
    })
    if (errors[field]) setErrors(({ [field]: _removed, ...rest }) => rest)
  }

  const showErrors = (fieldErrors, message) => {
    setErrors(fieldErrors)
    const names = Object.keys(fieldErrors).map((f) => FIELD_LABELS[f] ?? f)
    const count = names.length
    setBanner({ title: message || `Fix ${count} field${count === 1 ? '' : 's'} to continue`, items: names })
    requestAnimationFrame(() => bannerRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' }))
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    setBanner(null)
    const found = validateEmployee(values, { isCreate })
    if (Object.keys(found).length) return showErrors(found)

    setSubmitting(true)
    try {
      await onSubmit(toEmployeePayload(values, { isCreate }))
    } catch (error) {
      const { message, fields } = parseApiError(error)
      if (Object.keys(fields).length) showErrors(fields, message)
      else showErrors({}, message)
      setSubmitting(false)
    }
  }

  const field = (name) => ({ value: values[name], onChange: set(name), error: errors[name] })

  return (
    <form onSubmit={handleSubmit} noValidate className="max-w-215 space-y-6">
      {banner && (
        <div ref={bannerRef}>
          <Alert title={banner.title}>{banner.items.length > 0 && banner.items.join(', ')}</Alert>
        </div>
      )}
      {(departments.error || designations.error || managers.error) && (
        <Alert title="Some options could not be loaded">
          {departments.error || designations.error || managers.error}
        </Alert>
      )}

      <FormSection title="Personal information" subtitle="Basic details used on the profile and in the directory.">
        <TextInput label="First name" required autoComplete="off" {...field('first_name')} />
        <TextInput label="Last name" required autoComplete="off" {...field('last_name')} />
        <TextInput label="Work email" required type="email" placeholder="name@company.com" autoComplete="off" {...field('email')} />
        <TextInput label="Phone" type="tel" placeholder="+91 98765 43210" {...field('phone')} />
        <TextInput label="Date of birth" type="date" {...field('date_of_birth')} />
        <SelectInput label="Gender" options={GENDERS} placeholder="Not specified" {...field('gender')} />
        <TextArea label="Address" className="sm:col-span-2 lg:col-span-3" maxLength={500} {...field('address')} />
      </FormSection>

      <FormSection title="Job details" subtitle="Where this person sits in the organisation.">
        <TextInput label="Employee ID" required placeholder="EMP-0000" hint={codeHint} {...field('employee_code')} />
        <SelectInput
          label="Department" required options={departmentOptions}
          placeholder={departments.loading ? 'Loading…' : 'Choose a department'}
          hint={!departments.loading && departmentOptions.length === 0 ? 'No departments yet. Add one first.' : undefined}
          {...field('department_id')}
        />
        <SelectInput
          label="Designation" required options={designationOptions}
          disabled={!values.department_id}
          placeholder={!values.department_id ? 'Choose a department first' : designations.loading ? 'Loading…' : 'Choose a designation'}
          hint={values.department_id && !designations.loading && designationOptions.length === 0
            ? 'No designations in this department yet. Add one on the Designations page.' : undefined}
          {...field('designation_id')}
        />
        <SelectInput label="Reporting manager" options={managerOptions} placeholder="No manager" {...field('manager_id')} />
        <TextInput label="Joining date" required type="date" {...field('joining_date')} />
        <SelectInput label="Employment status" options={EMPLOYMENT_STATUS} {...field('employment_status')} />
        <SelectInput label="Employment type" options={EMPLOYMENT_TYPES} {...field('employment_type')} />
      </FormSection>

      <FormSection title="System access" subtitle="Decides which navigation and data they can see.">
        <SelectInput
          label="Role" options={roleOptions} className="sm:col-span-2 lg:col-span-3"
          hint="Employees see only their own profile. HR and Admin can manage everyone."
          {...field('role')}
        />
        {isCreate && (
          <>
            <TextInput
              label="Login email" type="email" placeholder="Same as work email" autoComplete="off"
              hint="Leave empty to sign in with the work email." className="lg:col-span-1 sm:col-span-2"
              {...field('login_email')}
            />
            <PasswordInput
              label="Temporary password" required autoComplete="new-password" className="sm:col-span-2"
              hint="At least 8 characters with a letter and a number. Share it privately; they choose their own at first sign-in."
              visible={showPassword} onVisibleChange={setShowPassword}
              extra={
                <GenerateButton
                  onClick={() => {
                    setValues((v) => ({ ...v, temporary_password: generatePassword() }))
                    setShowPassword(true)
                    setErrors(({ temporary_password: _removed, ...rest }) => rest)
                  }}
                />
              }
              {...field('temporary_password')}
            />
          </>
        )}
      </FormSection>

      <div className="flex justify-end gap-2 border-t border-line pt-5">
        <Button variant="secondary" onClick={onCancel} disabled={submitting}>Cancel</Button>
        <Button type="submit" loading={submitting}>{submitLabel}</Button>
      </div>
    </form>
  )
}

function FormSection({ title, subtitle, children }) {
  return (
    <section className="rounded-panel border border-line bg-surface p-5 sm:p-6">
      <h2 className="text-[15px] font-semibold">{title}</h2>
      <p className="mt-0.5 text-[13px] text-ink-secondary">{subtitle}</p>
      <div className="mt-5 grid gap-x-4 gap-y-4 sm:grid-cols-2 lg:grid-cols-3">{children}</div>
    </section>
  )
}
