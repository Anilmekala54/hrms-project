import { MailQuestion } from 'lucide-react'
import { useState } from 'react'
import Alert from '../components/common/Alert'
import AuthShell from '../components/auth/AuthShell'
import Button from '../components/common/Button'
import { TextInput } from '../components/common/FormControls'
import { forgotPassword } from '../services/authService'
import { parseApiError } from '../utils/errors'
import { EMAIL_PATTERN } from '../utils/linkToken'

/** "Forgot password?" Admin accounts get a reset link by email. Works without signing in. */
export default function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [error, setError] = useState('')
  const [formError, setFormError] = useState('')
  const [sent, setSent] = useState('')
  const [sending, setSending] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    if (sending) return
    setFormError('')
    const value = email.trim()
    if (!value) return setError('Enter your sign-in email.')
    if (!EMAIL_PATTERN.test(value)) return setError('Enter a valid email, like name@company.com.')
    setError('')

    setSending(true)
    try {
      const { message } = await forgotPassword(value)
      setSent(message)
    } catch (err) {
      const { message, fields } = parseApiError(err)
      if (fields.email) setError(fields.email)
      else setFormError(message)
    } finally {
      setSending(false)
    }
  }

  return (
    <AuthShell
      title="Forgot password?"
      subtitle="Enter your Admin sign-in email and we'll send you a link to set a new password."
      icon={MailQuestion}
    >
      {sent ? (
        <div className="mt-5 space-y-4">
          <Alert tone="success" title="Check your email">
            {sent} The link works once and expires in 15 minutes. Check your spam folder if it doesn't arrive.
          </Alert>
          <Button variant="secondary" className="w-full" onClick={() => setSent('')}>
            Send another link
          </Button>
        </div>
      ) : (
        <form onSubmit={submit} noValidate className="mt-5 space-y-4">
          {formError && <Alert>{formError}</Alert>}
          <TextInput
            label="Sign-in email" type="email" autoComplete="username" placeholder="name@company.com"
            value={email} onChange={(e) => setEmail(e.target.value)} error={error} autoFocus
          />
          <Button type="submit" loading={sending} className="w-full">Send reset link</Button>
          <p className="text-xs text-muted">
            Reset by email is for Admin accounts. HR and employees: ask your HR team or Admin to set a
            temporary password for you.
          </p>
        </form>
      )}
    </AuthShell>
  )
}
