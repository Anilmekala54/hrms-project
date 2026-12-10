import { useState } from 'react'
import { useAuth } from '../../context/useAuth'
import { requestEmailChange } from '../../services/authService'
import { parseApiError } from '../../utils/errors'
import { EMAIL_PATTERN } from '../../utils/linkToken'
import Alert from '../common/Alert'
import Button from '../common/Button'
import { TextInput } from '../common/FormControls'
import PasswordInput from '../common/PasswordInput'
import Panel from '../common/Panel'

const EMPTY = { email: '', password: '' }

/** Ask for a new sign-in email. It only changes after the link sent to it is opened. */
export default function ChangeEmailForm() {
  const { user } = useAuth()
  const [values, setValues] = useState(EMPTY)
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [sent, setSent] = useState(null)     // { message, new_email }
  const [sending, setSending] = useState(false)

  const set = (field) => (e) => setValues((v) => ({ ...v, [field]: e.target.value }))
  const cancel = () => {
    setValues(EMPTY)
    setErrors({})
    setFormError('')
  }

  const submit = async (event) => {
    event.preventDefault()
    if (sending) return
    setFormError('')
    setSent(null)
    const email = values.email.trim().toLowerCase()
    const found = {}
    if (!email) found.email = 'Enter the new email address.'
    else if (!EMAIL_PATTERN.test(email)) found.email = 'Enter a valid email, like name@company.com.'
    else if (email === user.email) found.email = 'This is already your sign-in email.'
    if (!values.password) found.password = 'Enter your current password.'
    setErrors(found)
    if (Object.keys(found).length) return

    setSending(true)
    try {
      setSent(await requestEmailChange(email, values.password))
      setValues(EMPTY)
    } catch (err) {
      const { message, fields } = parseApiError(err)
      setErrors({ email: fields.new_email, password: fields.current_password })
      if (!fields.new_email && !fields.current_password) setFormError(message)
    } finally {
      setSending(false)
    }
  }

  return (
    <Panel title="Change sign-in email"
      subtitle="We'll send a confirmation link to the new address. Your sign-in email stays the same until you open it.">
      <form onSubmit={submit} noValidate className="max-w-md space-y-4">
        {sent && (
          <Alert tone="success" title="Check the new inbox">
            {sent.message} After confirming you'll be signed out everywhere and sign in with {sent.new_email}.
          </Alert>
        )}
        {formError && <Alert>{formError}</Alert>}
        <TextInput label="Current sign-in email" value={user.email} disabled readOnly />
        <TextInput label="New email address" type="email" autoComplete="email" placeholder="name@company.com"
          value={values.email} onChange={set('email')} error={errors.email} />
        <PasswordInput label="Current password" autoComplete="current-password"
          hint="Needed to prove it's really you."
          value={values.password} onChange={set('password')} error={errors.password} />
        <div className="flex flex-wrap gap-2 pt-1">
          <Button type="submit" loading={sending}>Verify new email</Button>
          <Button variant="secondary" disabled={sending} onClick={cancel}>Cancel</Button>
        </div>
      </form>
    </Panel>
  )
}
