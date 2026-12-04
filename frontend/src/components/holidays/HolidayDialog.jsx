import { useState } from 'react'
import { createHoliday, updateHoliday } from '../../services/holidayService'
import { HOLIDAY_TYPES } from '../../utils/constants'
import { parseApiError } from '../../utils/errors'
import Alert from '../common/Alert'
import Button from '../common/Button'
import { SelectInput, TextInput } from '../common/FormControls'
import Modal from '../common/Modal'


/** Add or edit a holiday. Pass `holiday` to edit. Mount only while open. */
export default function HolidayDialog({ holiday, onClose, onSaved }) {
  const isNew = !holiday
  const [values, setValues] = useState({
    date: holiday?.date ?? '',
    name: holiday?.name ?? '',
    type: holiday?.type ?? 'public',
  })
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)

  const set = (field) => (e) => {
    setValues((v) => ({ ...v, [field]: e.target.value }))
    if (errors[field]) setErrors(({ [field]: _gone, ...rest }) => rest)
  }

  const submit = async (event) => {
    event.preventDefault()
    const found = {}
    if (!values.date) found.date = 'Choose a date.'
    if (values.name.trim().length < 2) found.name = 'Enter the holiday name.'
    setErrors(found)
    setFormError('')
    if (Object.keys(found).length) return

    setSaving(true)
    try {
      const payload = { date: values.date, name: values.name.trim(), type: values.type }
      const saved = isNew ? await createHoliday(payload) : await updateHoliday(holiday.id, payload)
      onSaved(saved, isNew)
      onClose()
    } catch (err) {
      const { message, fields } = parseApiError(err)
      setErrors(fields)
      if (!Object.keys(fields).length) setFormError(message)
      setSaving(false)
    }
  }

  return (
    <Modal
      open
      onClose={onClose}
      title={isNew ? 'Add holiday' : `Edit ${holiday.name}`}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={saving}>Cancel</Button>
          <Button type="submit" form="holiday-form" loading={saving}>{isNew ? 'Save holiday' : 'Save changes'}</Button>
        </>
      }
    >
      <form id="holiday-form" onSubmit={submit} noValidate className="space-y-4">
        {formError && <Alert>{formError}</Alert>}
        <TextInput label="Date" required type="date" value={values.date} onChange={set('date')} error={errors.date} />
        <TextInput label="Holiday" required placeholder="e.g. Republic Day" maxLength={100}
          value={values.name} onChange={set('name')} error={errors.name} />
        <SelectInput label="Type" options={HOLIDAY_TYPES} value={values.type} onChange={set('type')}
          hint={HOLIDAY_TYPES.find((t) => t.value === values.type)?.hint} />
        {!isNew && (
          <p className="text-xs text-ink-secondary">Leave requests covering the old or new date are recounted automatically.</p>
        )}
      </form>
    </Modal>
  )
}
