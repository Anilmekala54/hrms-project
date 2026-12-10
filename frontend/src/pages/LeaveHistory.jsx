import { CalendarDays, Plus } from 'lucide-react'
import { useState } from 'react'
import { useLocation } from 'react-router'
import Alert from '../components/common/Alert'
import Badge from '../components/common/Badge'
import Button from '../components/common/Button'
import EmptyState from '../components/common/EmptyState'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import PageHeader from '../components/common/PageHeader'
import { usePageTitle } from '../components/layout/PageTitle'
import useApi from '../hooks/useApi'
import { cancelLeaveRequest, getMyLeaveRequests } from '../services/leaveService'
import { parseApiError } from '../utils/errors'
import { LEAVE_STATUS, dateRange, days, shortType } from '../utils/leave'

const th = 'px-4 py-2.5 text-left text-xs font-medium text-ink-secondary'

/** Leave History (design page 23): every request you have made. */
export default function LeaveHistory() {
  usePageTitle('Leave History')
  const location = useLocation()
  const requests = useApi(getMyLeaveRequests)
  const [notice, setNotice] = useState(location.state?.submitted ? 'Leave request submitted. You will see the decision here.' : '')
  const [error, setError] = useState('')
  const [cancelling, setCancelling] = useState(null)

  if (requests.loading && !requests.data) return <FullPageSpinner />
  if (requests.error) return <LoadError message={requests.error} onRetry={requests.reload} />

  const cancel = async (request) => {
    setCancelling(request.id)
    setError('')
    try {
      await cancelLeaveRequest(request.id)
      setNotice(`Your ${request.leave_type.name.toLowerCase()} request for ${dateRange(request.start_date, request.end_date)} was cancelled.`)
      requests.reload()
    } catch (err) {
      setError(parseApiError(err).message)
    } finally {
      setCancelling(null)
    }
  }

  return (
    <>
      <PageHeader title="Leave History" subtitle="Every request you have made"
        actions={<Button to="/me/leave/apply" icon={Plus}>Apply for leave</Button>} />
      {notice && <Alert tone="success" className="mb-4">{notice}</Alert>}
      {error && <Alert className="mb-4">{error}</Alert>}

      <div className="rounded-panel border border-line bg-surface">
        {requests.data.length === 0 ? (
          <EmptyState icon={CalendarDays} title="No leave requests yet"
            action={<Button to="/me/leave/apply" icon={Plus}>Apply for leave</Button>}>
            Requests you make appear here with their status.
          </EmptyState>
        ) : (
          <div className="relative overflow-x-auto">
            <table className="w-full min-w-150 text-[13px]">
              <thead className="bg-page">
                <tr className="border-b border-line">
                  <th className={th}>Type</th>
                  <th className={th}>Dates</th>
                  <th className={th}>Days</th>
                  <th className={th}>Reason</th>
                  <th className={th}>Status</th>
                  <th className={th}><span className="sr-only">Actions</span></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {requests.data.map((r) => {
                  const meta = LEAVE_STATUS[r.status]
                  return (
                    <tr key={r.id} className="h-11 align-top">
                      <td className="px-4 py-3 text-sm font-medium">{shortType(r.leave_type.name)}</td>
                      <td className="px-4 py-3 text-ink-secondary">{dateRange(r.start_date, r.end_date)}{r.half_day && ' (half)'}</td>
                      <td className="tabular px-4 py-3">{days(r.days)}</td>
                      <td className="max-w-xs px-4 py-3 text-ink-secondary">
                        {r.reason}
                        {r.decision_note && <span className="mt-1 block text-xs text-ink">Note from {r.decided_by_name}: {r.decision_note}</span>}
                      </td>
                      <td className="px-4 py-3"><Badge tone={meta.tone}>{meta.label}</Badge></td>
                      <td className="px-2 py-2 text-right">
                        {r.status === 'pending' && (
                          <Button variant="secondary" size="sm" loading={cancelling === r.id} onClick={() => cancel(r)}>Cancel</Button>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  )
}
