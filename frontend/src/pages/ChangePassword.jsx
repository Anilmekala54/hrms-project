import { ArrowLeft, KeyRound } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router'
import Alert from '../components/common/Alert'
import Button from '../components/common/Button'
import FullPageSpinner from '../components/common/FullPageSpinner'
import PasswordInput from '../components/common/PasswordInput'
import { useAuth } from '../context/useAuth'
import { homePathFor } from '../routes/ProtectedRoute'
import { COMPANY_NAME } from '../utils/constants'
import { checkPassword } from '../utils/employeeValidation'
import { parseApiError } from '../utils/errors'

/**
 * Change your own password. Used in two ways:
 *  - forced: right after signing in with a temporary password (no way around it)
 *  - voluntary: from the account menu
 */
export default function ChangePassword() {
  const { user, initializing, changePassword, logout } = useAuth()
  const navigate = useNavigate()
  const [values, setValues] = useState({ current: '', next: '', confirm: '' })
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    document.title = `Change password · ${COMPANY_NAME}`
  }, [])

  if (initializing) return <FullPageSpinner />
  if (!user) return <Navigate to="/login" replace />

  const forced = user.must_change_password
  const set = (field) => (e) => setValues((v) => ({ ...v, [field]: e.target.value }))

  const submit = async (event) => {
    event.preventDefault()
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
      const updated = await changePassword(values.current, values.next)
      navigate(homePathFor(updated), { replace: true, state: { passwordChanged: true } })
    } catch (error) {
      const { message, fields } = parseApiError(error)
      setErrors({ current: fields.current_password, next: fields.new_password })
      if (!fields.current_password && !fields.new_password) setFormError(message)
      setSaving(false)
    }
  }

  return (
    <div className="flex min-h-svh items-center justify-center px-4 pt-[calc(2.5rem+env(safe-area-inset-top))] pb-[calc(2.5rem+env(safe-area-inset-bottom))]">
      <div className="w-full max-w-sm">
        <div className="rounded-panel border border-line bg-surface p-6 sm:p-8">
          <span className="flex size-10 items-center justify-center rounded-full bg-primary-tint text-primary">
            <KeyRound size={20} aria-hidden="true" />
          </span>
          <h1 className="mt-4 text-[22px] font-semibold leading-7">
            {forced ? 'Choose your own password' : 'Change password'}
          </h1>
          <p className="mt-1 text-ink-secondary">
            {forced
              ? 'You signed in with a temporary password. Set a new one to continue.'
              : 'You will stay signed in here and be signed out everywhere else.'}
          </p>

          {formError && <Alert className="mt-5">{formError}</Alert>}

          <form onSubmit={submit} noValidate className="mt-5 space-y-4">
            {/* Lets password managers know which account this is */}
            <input type="email" name="username" autoComplete="username" value={user.email} readOnly hidden />
            <PasswordInput
              label={forced ? 'Temporary password' : 'Current password'}
              autoComplete="current-password"
              value={values.current} onChange={set('current')} error={errors.current} autoFocus
            />
            <PasswordInput
              label="New password" autoComplete="new-password"
              hint="At least 8 characters, with a letter and a number."
              value={values.next} onChange={set('next')} error={errors.next}
            />
            <PasswordInput
              label="Confirm new password" autoComplete="new-password"
              value={values.confirm} onChange={set('confirm')} error={errors.confirm}
            />
            <Button type="submit" loading={saving} className="w-full">Save new password</Button>
          </form>
        </div>

        <div className="mt-4 text-center text-[13px]">
          {forced ? (
            <button type="button" onClick={logout} className="text-ink-secondary hover:text-ink">
              Sign out instead
            </button>
          ) : (
            <Link to={homePathFor(user)} className="inline-flex items-center gap-1.5 text-ink-secondary hover:text-ink">
              <ArrowLeft size={14} aria-hidden="true" /> Back to the app
            </Link>
          )}
        </div>
      </div>
    </div>
  )
}
