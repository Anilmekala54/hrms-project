import { useState } from 'react'
import { useNavigate } from 'react-router'
import { useAuth } from '../../context/useAuth'
import { changePassword } from '../../services/authService'
import { checkPassword } from '../../utils/employeeValidation'
import { parseApiError } from '../../utils/errors'
import Alert from '../common/Alert'
import Button from '../common/Button'
import PasswordInput from '../common/PasswordInput'
import Panel from '../common/Panel'

const EMPTY = { current: '', next: '', confirm: '' }

/** Change password, then sign in again with it (every session is signed out). */
export default function ChangePasswordForm() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [values, setValues] = useState(EMPTY)
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)

  const set = (field) => (e) => setValues((v) => ({ ...v, [field]: e.target.value }))

  const submit = async (event) => {
    event.preventDefault()
    if (saving) return
    setFormError('')
    const found = {}
    if (!values.current) found.current = 'Enter your current password.'
    const rule = checkPassword(values.next)
    if (rule) found.next = rule
    else if (values.next === values.current) found.next = 'Choose a password different from your current one.'
    if (!found.next && values.confirm !== values.next) found.confirm = 'Passwords do not match.'
    setErrors(found)
    if (Object.keys(found).length) return

    setSaving(true)
    try {
      await changePassword(values.current, values.next, values.confirm)
      logout()
      navigate('/login', {
        replace: true,
        state: { notice: 'Your password was changed and all devices were signed out. Sign in with your new password.', email: user.email },
      })
    } catch (err) {
      const { message, fields } = parseApiError(err)
      setErrors({ current: fields.current_password, next: fields.new_password, confirm: fields.confirm_new_password })
      if (!fields.current_password && !fields.new_password && !fields.confirm_new_password) setFormError(message)
      setSaving(false)
    }
  }

  return (
    <Panel title="Change password" subtitle="After the change you'll be signed out on every device, including this one.">
      <form onSubmit={submit} noValidate className="max-w-md space-y-4">
        {formError && <Alert>{formError}</Alert>}
        <input type="email" name="username" autoComplete="username" value={user.email} readOnly hidden />
        <PasswordInput label="Current password" autoComplete="current-password"
          value={values.current} onChange={set('current')} error={errors.current} />
        <PasswordInput label="New password" autoComplete="new-password"
          hint="At least 8 characters, with a letter and a number."
          value={values.next} onChange={set('next')} error={errors.next} />
        <PasswordInput label="Confirm new password" autoComplete="new-password"
          value={values.confirm} onChange={set('confirm')} error={errors.confirm} />
        <div className="flex flex-wrap gap-2 pt-1">
          <Button type="submit" loading={saving}>Update password</Button>
          <Button variant="secondary" disabled={saving} onClick={() => { setValues(EMPTY); setErrors({}); setFormError('') }}>
            Clear
          </Button>
        </div>
      </form>
    </Panel>
  )
}
