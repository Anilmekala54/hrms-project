import { KeyRound, LinkIcon } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import AuthShell from '../components/auth/AuthShell'
import Alert from '../components/common/Alert'
import Button from '../components/common/Button'
import PasswordInput from '../components/common/PasswordInput'
import { useAuth } from '../context/useAuth'
import { resetPassword } from '../services/authService'
import { checkPassword } from '../utils/employeeValidation'
import { parseApiError } from '../utils/errors'
import { clearLinkToken, readLinkToken } from '../utils/linkToken'

/** Opened from the reset email: /reset-password#token=... */
export default function ResetPassword() {
  const { logout } = useAuth()
  const navigate = useNavigate()
  const [token] = useState(readLinkToken)
  const [values, setValues] = useState({ next: '', confirm: '' })
  const [errors, setErrors] = useState({})
  const [linkError, setLinkError] = useState(token ? '' : 'This link is incomplete. Open the link from the email again, or request a new one.')
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(clearLinkToken, [])

  const set = (field) => (e) => setValues((v) => ({ ...v, [field]: e.target.value }))

  const submit = async (event) => {
    event.preventDefault()
    if (saving) return
    setFormError('')
    const found = {}
    const rule = checkPassword(values.next)
    if (rule) found.next = rule
    else if (values.confirm !== values.next) found.confirm = 'Passwords do not match.'
    setErrors(found)
    if (Object.keys(found).length) return

    setSaving(true)
    try {
      const { message } = await resetPassword(token, values.next, values.confirm)
      logout()   // any session in this browser is no longer valid
      navigate('/login', { replace: true, state: { notice: message } })
    } catch (err) {
      const { message, fields } = parseApiError(err)
      if (err.response?.status === 400) setLinkError(message)
      else if (fields.new_password || fields.confirm_new_password) {
        setErrors({ next: fields.new_password, confirm: fields.confirm_new_password })
      } else setFormError(message)
      setSaving(false)
    }
  }

  if (linkError) {
    return (
      <AuthShell title="Link can't be used" icon={LinkIcon}>
        <Alert className="mt-5">{linkError}</Alert>
        <Button to="/forgot-password" className="mt-4 w-full">Request a new link</Button>
      </AuthShell>
    )
  }

  return (
    <AuthShell title="Set a new password" subtitle="You'll be signed out everywhere and can then sign in with it."
      icon={KeyRound}>
      <form onSubmit={submit} noValidate className="mt-5 space-y-4">
        {formError && <Alert>{formError}</Alert>}
        <PasswordInput
          label="New password" autoComplete="new-password" autoFocus
          hint="At least 8 characters, with a letter and a number."
          value={values.next} onChange={set('next')} error={errors.next}
        />
        <PasswordInput
          label="Confirm new password" autoComplete="new-password"
          value={values.confirm} onChange={set('confirm')} error={errors.confirm}
        />
        <Button type="submit" loading={saving} className="w-full">Reset password</Button>
      </form>
    </AuthShell>
  )
}
