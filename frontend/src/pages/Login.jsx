import { useEffect, useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router'
import Alert from '../components/common/Alert'
import Button from '../components/common/Button'
import { TextInput } from '../components/common/FormControls'
import FullPageSpinner from '../components/common/FullPageSpinner'
import Logo from '../components/common/Logo'
import PasswordInput from '../components/common/PasswordInput'
import { useAuth } from '../context/useAuth'
import { homePathFor } from '../routes/ProtectedRoute'
import { COMPANY_NAME, isStaff } from '../utils/constants'
import { requestInstall, useInstallState } from '../pwa/installPrompt'
import { parseApiError } from '../utils/errors'

import { EMAIL_PATTERN } from '../utils/linkToken'

export default function Login() {
  const { user, initializing, login } = useAuth()
  const install = useInstallState()
  const navigate = useNavigate()
  const location = useLocation()

  // After a password reset or email change, those pages send a notice (and the new email)
  const notice = location.state?.notice
  const [email, setEmail] = useState(location.state?.email ?? '')
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    document.title = `Sign in · ${COMPANY_NAME}`
  }, [])

  if (initializing) return <FullPageSpinner />
  if (user) return <Navigate to={homePathFor(user)} replace />

  const validate = () => {
    const next = {}
    if (!email.trim()) next.email = 'Enter your work email.'
    else if (!EMAIL_PATTERN.test(email.trim())) next.email = 'Enter a valid email, like name@company.com.'
    if (!password) next.password = 'Enter your password.'
    setErrors(next)
    return Object.keys(next).length === 0
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    setFormError('')
    if (!validate()) return

    setSubmitting(true)
    try {
      const signedIn = await login(email.trim(), password)
      // Go back to the page they wanted, if they are allowed to see it
      const wanted = location.state?.from
      const staffOnlyArea = wanted && !wanted.startsWith('/me')
      const canUseWanted = wanted && (isStaff(signedIn) || !staffOnlyArea)
      navigate(canUseWanted ? wanted : homePathFor(signedIn), { replace: true })
    } catch (error) {
      setFormError(parseApiError(error, 'Could not sign in. Please try again.').message)
      setSubmitting(false)
    }
  }

  return (
    <div className="flex min-h-svh items-center justify-center px-4 pt-[calc(2.5rem+env(safe-area-inset-top))] pb-[calc(2.5rem+env(safe-area-inset-bottom))]">
      <div className="w-full max-w-sm">
        <div className="mb-6 flex justify-center">
          <Logo size="lg" />
        </div>

        <div className="rounded-panel border border-line bg-surface p-6 sm:p-8">
          <h1 className="text-[22px] font-semibold leading-7">Sign in</h1>
          <p className="mt-1 text-ink-secondary">Use your work email and password.</p>

          {notice && !formError && <Alert tone="success" className="mt-5">{notice}</Alert>}
          {formError && <Alert className="mt-5">{formError}</Alert>}

          <form onSubmit={handleSubmit} noValidate className="mt-5 space-y-4">
            <TextInput
              label="Work email"
              type="email"
              autoComplete="username"
              placeholder="name@company.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              error={errors.email}
              autoFocus={!email}
            />

            <PasswordInput
              label="Password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              error={errors.password}
              autoFocus={Boolean(email)}
            />
            <div className="-mt-2 text-right">
              <Link to="/forgot-password" className="text-[13px] font-medium text-primary hover:underline">
                Forgot password?
              </Link>
            </div>

            <Button type="submit" loading={submitting} className="w-full">
              Sign in
            </Button>
          </form>
        </div>

        <p className="mt-4 text-center text-xs text-muted">
          Can&apos;t sign in? Contact HR or your administrator.
        </p>
        {install.available && (
          <p className="mt-3 text-center">
            <button type="button" onClick={requestInstall} className="text-[13px] font-medium text-primary hover:underline">
              Install HRMS app on this device
            </button>
          </p>
        )}
      </div>
    </div>
  )
}
