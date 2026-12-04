import { Check, Copy } from 'lucide-react'
import { useState } from 'react'
import { resetEmployeePassword } from '../../services/employeeService'
import { checkPassword, generatePassword } from '../../utils/employeeValidation'
import { parseApiError } from '../../utils/errors'
import Alert from '../common/Alert'
import Button from '../common/Button'
import Modal from '../common/Modal'
import PasswordInput, { GenerateButton } from '../common/PasswordInput'

/**
 * Admin/HR sets a new temporary password. The employee is signed out
 * everywhere and must choose their own password at next sign-in.
 * Mount it only while open (so each opening starts fresh).
 */
export default function ResetPasswordDialog({ employee, onClose, onReset }) {
  const [password, setPassword] = useState(generatePassword)
  const [fieldError, setFieldError] = useState('') // problem with the password itself
  const [formError, setFormError] = useState('') // anything else (e.g. not allowed)
  const [saving, setSaving] = useState(false)
  const [done, setDone] = useState(false)
  const [copied, setCopied] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    setFormError('')
    setFieldError(checkPassword(password))
    if (checkPassword(password)) return

    setSaving(true)
    try {
      onReset(await resetEmployeePassword(employee.id, password))
      setDone(true)
    } catch (err) {
      const { message, fields } = parseApiError(err)
      if (fields.temporary_password) setFieldError(fields.temporary_password)
      else setFormError(message)
    } finally {
      setSaving(false)
    }
  }

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(password)
      setCopied(true)
    } catch {
      /* clipboard blocked: the password is visible to copy by hand */
    }
  }

  return (
    <Modal
      open
      onClose={onClose}
      title={done ? 'Password reset' : `Reset password for ${employee.full_name}`}
      footer={
        done ? (
          <Button onClick={onClose}>Done</Button>
        ) : (
          <>
            <Button variant="secondary" onClick={onClose} disabled={saving}>Cancel</Button>
            <Button type="submit" form="reset-password" loading={saving}>Reset password</Button>
          </>
        )
      }
    >
      {done ? (
        <div className="space-y-4 text-ink-secondary">
          <p>
            Share this temporary password with <strong className="text-ink">{employee.full_name}</strong> privately.
            They will be asked to choose their own password when they sign in.
          </p>
          <div className="flex items-center gap-2 rounded-control border border-line-strong bg-page px-3 py-2">
            <code className="tabular flex-1 text-base text-ink">{password}</code>
            <Button variant="secondary" size="sm" icon={copied ? Check : Copy} onClick={copy}>
              {copied ? 'Copied' : 'Copy'}
            </Button>
          </div>
          <p className="text-[13px]">This password is not shown again.</p>
        </div>
      ) : (
        <form id="reset-password" onSubmit={submit} noValidate className="space-y-4">
          <p className="text-ink-secondary">
            They will be signed out on every device and must choose a new password at next sign-in.
          </p>
          <PasswordInput
            label="New temporary password" autoComplete="new-password" defaultVisible
            value={password} onChange={(e) => setPassword(e.target.value)}
            extra={<GenerateButton onClick={() => setPassword(generatePassword())} />}
            error={fieldError}
          />
          {formError && <Alert>{formError}</Alert>}
        </form>
      )}
    </Modal>
  )
}
