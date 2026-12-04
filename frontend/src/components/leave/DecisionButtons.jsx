import { useState } from 'react'
import { useAuth } from '../../context/AuthContext'
import { decideLeave } from '../../services/leaveService'
import { parseApiError } from '../../utils/errors'
import { LEAVE_CHANGED, dateRange, days } from '../../utils/leave'
import Alert from '../common/Alert'
import Button from '../common/Button'
import { TextArea } from '../common/FormControls'
import Modal from '../common/Modal'


/**
 * Approve / Reject for a pending request.
 *   onDone(updatedRequest) runs after a decision; onError(message) if it fails.
 */
export default function DecisionButtons({ request, onDone, onError }) {
  const { user } = useAuth()
  const [busy, setBusy] = useState('')
  const [rejecting, setRejecting] = useState(false)

  // The API refuses this too; hiding the buttons avoids a confusing error
  if (user?.employee && user.employee.id === request.employee.id) {
    return <span className="text-xs text-ink-secondary">Your own request</span>
  }

  const decide = async (approve, note) => {
    setBusy(approve ? 'approve' : 'reject')
    try {
      const updated = await decideLeave(request.id, approve, note)
      window.dispatchEvent(new Event(LEAVE_CHANGED))
      setRejecting(false)
      onDone(updated)
    } catch (err) {
      onError(parseApiError(err).message)
    } finally {
      setBusy('')
    }
  }

  return (
    <div className="flex gap-2">
      <Button size="sm" loading={busy === 'approve'} disabled={!!busy} onClick={() => decide(true)}>Approve</Button>
      <Button size="sm" variant="secondary" disabled={!!busy} onClick={() => setRejecting(true)}>Reject</Button>
      {rejecting && (
        <RejectDialog request={request} busy={busy === 'reject'} onClose={() => setRejecting(false)}
          onReject={(note) => decide(false, note)} />
      )}
    </div>
  )
}

function RejectDialog({ request, busy, onClose, onReject }) {
  const [note, setNote] = useState('')
  return (
    <Modal
      open
      onClose={onClose}
      title="Reject leave request?"
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={busy}>Cancel</Button>
          <Button variant="danger" loading={busy} onClick={() => onReject(note.trim() || null)}>Reject</Button>
        </>
      }
    >
      <div className="space-y-4">
        <Alert tone="info">
          {request.employee.full_name} · {request.leave_type.name} · {dateRange(request.start_date, request.end_date)} ·{' '}
          {days(request.days)} day(s)
        </Alert>
        <TextArea label="Note to the employee" hint="Optional. They see it in their leave history."
          maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} autoFocus />
      </div>
    </Modal>
  )
}
