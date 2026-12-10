import { LinkIcon, MailCheck } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import AuthShell from '../components/auth/AuthShell'
import Alert from '../components/common/Alert'
import Button from '../components/common/Button'
import { useAuth } from '../context/useAuth'
import { confirmEmailChange } from '../services/authService'
import { parseApiError } from '../utils/errors'
import { clearLinkToken, readLinkToken } from '../utils/linkToken'

/**
 * Opened from the confirmation email: /verify-email#token=...
 * Needs a click on "Confirm", so email security scanners that open links
 * automatically can't use the link up.
 */
export default function VerifyEmail() {
  const { logout } = useAuth()
  const navigate = useNavigate()
  const [token] = useState(readLinkToken)
  const [linkError, setLinkError] = useState(token ? '' : 'This link is incomplete. Open the link from the email again.')
  const [confirming, setConfirming] = useState(false)

  useEffect(clearLinkToken, [])

  const confirm = async () => {
    if (confirming) return
    setConfirming(true)
    try {
      const { message, email } = await confirmEmailChange(token)
      logout()   // every session was signed out by the change
      navigate('/login', { replace: true, state: { notice: message, email } })
    } catch (err) {
      const { message, fields } = parseApiError(err)
      setLinkError(fields.new_email || message)
      setConfirming(false)
    }
  }

  if (linkError) {
    return (
      <AuthShell title="Email not changed" icon={LinkIcon}>
        <Alert className="mt-5">{linkError}</Alert>
        <p className="mt-4 text-[13px] text-ink-secondary">
          Your sign-in email is unchanged. Sign in with it and request a new confirmation link from
          Account security.
        </p>
      </AuthShell>
    )
  }

  return (
    <AuthShell title="Confirm your new email"
      subtitle="Your sign-in email changes when you confirm. You'll then be signed out everywhere and can sign in with the new address."
      icon={MailCheck}>
      <Button className="mt-5 w-full" loading={confirming} onClick={confirm}>Confirm email change</Button>
    </AuthShell>
  )
}
