import { useState } from 'react'
import { createDesignation, updateDesignation } from '../../services/designationService'
import { parseApiError } from '../../utils/errors'
import Alert from '../common/Alert'
import Button from '../common/Button'
import { SelectInput, TextInput } from '../common/FormControls'
import Modal from '../common/Modal'

const LEVEL = /^L\d{1,2}$/i

/**
 * Add or edit a designation. Pass `designation` to edit; leave it out to add.
 * Mount only while open, so each opening starts with fresh values.
 */
export default function DesignationDialog({ designation, departments, defaultDepartmentId = '', onClose, onSaved }) {
  const isNew = !designation
  const [values, setValues] = useState({
    title: designation?.title ?? '',
    department_id: designation ? String(designation.department.id) : String(defaultDepartmentId),
    level: designation?.level ?? '',
    is_active: designation?.is_active ?? true,
  })
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)

  // When editing, keep the current department in the list even if it was deactivated
  const departmentOptions = departments.map((d) => ({ value: String(d.id), label: d.name }))
  if (designation && !departmentOptions.some((o) => o.value === values.department_id)) {
    departmentOptions.push({ value: String(designation.department.id), label: designation.department.name })
  }

  const set = (field) => (e) => {
    setValues((v) => ({ ...v, [field]: e.target.value }))
    if (errors[field]) setErrors(({ [field]: _removed, ...rest }) => rest) // clear the error once they edit
  }

  const submit = async (event) => {
    event.preventDefault()
    const found = {}
    if (values.title.trim().length < 2) found.title = 'Enter a job title (at least 2 characters).'
    if (!values.department_id) found.department_id = 'Choose a department.'
    if (values.level.trim() && !LEVEL.test(values.level.trim())) found.level = 'Use a level like L1, L2 or L3.'
    setErrors(found)
    setFormError('')
    if (Object.keys(found).length) return

    const payload = {
      title: values.title.trim(),
      department_id: Number(values.department_id),
      level: values.level.trim() || null,
    }
    setSaving(true)
    try {
      const saved = isNew
        ? await createDesignation(payload)
        : await updateDesignation(designation.id, { ...payload, is_active: values.is_active })
      onSaved(saved, isNew)
      onClose()
    } catch (error) {
      const parsed = parseApiError(error)
      setErrors(parsed.fields)
      if (!Object.keys(parsed.fields).length) setFormError(parsed.message)
      setSaving(false)
    }
  }

  return (
    <Modal
      open
      onClose={onClose}
      title={isNew ? 'Add designation' : `Edit ${designation.title}`}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={saving}>Cancel</Button>
          <Button type="submit" form="designation-form" loading={saving}>
            {isNew ? 'Save designation' : 'Save changes'}
          </Button>
        </>
      }
    >
      <form id="designation-form" onSubmit={submit} noValidate className="space-y-4">
        {formError && <Alert>{formError}</Alert>}
        <TextInput label="Job title" required placeholder="e.g. Senior Engineer" maxLength={100} autoFocus
          value={values.title} onChange={set('title')} error={errors.title} />
        <SelectInput label="Department" required options={departmentOptions} placeholder="Choose a department"
          value={values.department_id} onChange={set('department_id')} error={errors.department_id}
          hint={!isNew && designation.employee_count > 0
            ? 'Held by employees, so it stays in this department.' : undefined}
          disabled={!isNew && designation.employee_count > 0} />
        <TextInput label="Level" placeholder="e.g. L2" hint="Optional seniority level: L1, L2, L3…" maxLength={3}
          value={values.level} onChange={set('level')} error={errors.level} />
        {!isNew && (
          <label className="flex items-start gap-2.5 text-sm">
            <input
              type="checkbox"
              checked={values.is_active}
              onChange={(e) => setValues((v) => ({ ...v, is_active: e.target.checked }))}
              className="mt-0.5 size-4 accent-primary"
            />
            <span>
              Active
              <span className="block text-[13px] text-ink-secondary">
                Inactive designations can&apos;t be given to new employees. People who already hold it keep it.
              </span>
            </span>
          </label>
        )}
      </form>
    </Modal>
  )
}
