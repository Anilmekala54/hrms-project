import { useState } from 'react'
import { setEmployeeStatus } from '../../services/employeeService'
import { parseApiError } from '../../utils/errors'
import Alert from '../common/Alert'
import Button from '../common/Button'
import Modal from '../common/Modal'

/**
 * Confirm deactivating / reactivating an employee.
 * Deactivated employees keep their records but can no longer sign in.
 */
export default function StatusChangeDialog({ employee, onClose, onChanged }) {
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const deactivating = employee?.employment_status !== 'inactive'

  const confirm = async () => {
    setSaving(true)
    setError('')
    try {
      const updated = await setEmployeeStatus(employee.id, deactivating ? 'inactive' : 'active')
      onChanged(updated)
      onClose()
    } catch (err) {
      setError(parseApiError(err).message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal
      open={Boolean(employee)}
      onClose={onClose}
      title={deactivating ? 'Deactivate employee?' : 'Reactivate employee?'}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={saving}>Cancel</Button>
          <Button variant={deactivating ? 'danger' : 'primary'} onClick={confirm} loading={saving}>
            {deactivating ? 'Deactivate' : 'Reactivate'}
          </Button>
        </>
      }
    >
      {employee && (
        <div className="space-y-3 text-ink-secondary">
          {deactivating ? (
            <p>
              <strong className="text-ink">{employee.full_name}</strong> will be marked inactive and{' '}
              <strong className="text-ink">can no longer sign in</strong>. Their records are kept and you can reactivate them later.
            </p>
          ) : (
            <p>
              <strong className="text-ink">{employee.full_name}</strong> will be set to Active and can sign in again with their existing password.
            </p>
          )}
          {error && <Alert>{error}</Alert>}
        </div>
      )}
    </Modal>
  )
}
