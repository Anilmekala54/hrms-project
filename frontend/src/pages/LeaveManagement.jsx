import { CalendarDays } from 'lucide-react'
import { useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import Alert from '../components/common/Alert'
import Badge from '../components/common/Badge'
import EmptyState from '../components/common/EmptyState'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import PageHeader from '../components/common/PageHeader'
import Spinner from '../components/common/Spinner'
import Tabs from '../components/common/Tabs'
import DecisionButtons from '../components/leave/DecisionButtons'
import { usePageTitle } from '../components/layout/PageTitle'
import useApi from '../hooks/useApi'
import { listDepartments } from '../services/departmentService'
import { getLeaveRequests } from '../services/leaveService'
import { LEAVE_STATUS, dateRange, days, shortType } from '../utils/leave'

const th = 'px-4 py-2.5 text-left text-xs font-medium text-ink-secondary'
const control =
  'h-11 rounded-control border border-line-strong bg-surface px-3 pr-8 text-sm focus:outline-2 focus:-outline-offset-1 focus:outline-primary sm:h-9'

/** Leave Management (design page 10): review and decide on leave requests. */
export default function LeaveManagement() {
  usePageTitle('Leave Management')
  const [params, setParams] = useSearchParams()
  const tab = params.get('status') ?? 'pending'           // pending | approved | rejected | all
  const departmentId = params.get('department_id') || ''
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')

  const departments = useApi(listDepartments)
  const list = useApi(
    () => getLeaveRequests({ status: tab === 'all' ? '' : tab, department_id: departmentId }),
    [tab, departmentId],
  )

  const update = (changes) => {
    const next = new URLSearchParams(params)
    Object.entries(changes).forEach(([k, v]) => (v == null || v === '' ? next.delete(k) : next.set(k, v)))
    setParams(next, { replace: true })
    setNotice('')
    setError('')
  }

  const counts = list.data?.counts
  const tabs = [
    { value: 'pending', label: `Pending · ${counts?.pending ?? '…'}` },
    { value: 'approved', label: `Approved · ${counts?.approved ?? '…'}` },
    { value: 'rejected', label: `Rejected · ${counts?.rejected ?? '…'}` },
    { value: 'all', label: `All · ${list.data?.total ?? '…'}` },
  ]

  return (
    <>
      <PageHeader title="Leave Management" subtitle="Review and decide on leave requests" />
      <Tabs tabs={tabs} value={tab} onChange={(v) => update({ status: v === 'pending' ? null : v })} />

      <div className="mb-4 flex flex-wrap items-center gap-3">
        <select aria-label="Filter by department" value={departmentId} className={control}
          onChange={(e) => update({ department_id: e.target.value })}>
          <option value="">All departments</option>
          {(departments.data ?? []).map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
        </select>
        {list.loading && list.data && <Spinner className="text-muted" />}
      </div>
      {notice && <Alert tone="success" className="mb-4">{notice}</Alert>}
      {error && <Alert className="mb-4">{error}</Alert>}

      <div className="rounded-panel border border-line bg-surface">
        {list.loading && !list.data ? (
          <FullPageSpinner />
        ) : list.error ? (
          <div className="p-4"><LoadError message={list.error} onRetry={list.reload} /></div>
        ) : list.data.items.length === 0 ? (
          <EmptyState icon={CalendarDays} title={tab === 'pending' ? 'Nothing waiting for a decision' : 'No requests here'}>
            {tab === 'pending' ? 'New leave requests appear here.' : 'Try another tab or department.'}
          </EmptyState>
        ) : (
          <div className="relative overflow-x-auto">
            <table className="w-full min-w-200 text-[13px]">
              <thead className="bg-page">
                <tr className="border-b border-line">
                  <th className={th}>Employee</th>
                  <th className={th}>Type</th>
                  <th className={th}>Dates</th>
                  <th className={th}>Days</th>
                  <th className={th}>Reason</th>
                  <th className={th}>Status</th>
                  <th className={th}>{tab === 'pending' || tab === 'all' ? 'Actions' : 'Decided by'}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {list.data.items.map((r) => {
                  const meta = LEAVE_STATUS[r.status]
                  return (
                    <tr key={r.id} className="h-11">
                      <td className="px-4 py-2.5">
                        <Link to={`/employees/${r.employee.id}`} className="text-sm font-medium hover:text-primary">{r.employee.full_name}</Link>
                        <span className="block text-xs text-ink-secondary">{r.employee.department}</span>
                      </td>
                      <td className="px-4 py-2.5">{shortType(r.leave_type.name)}</td>
                      <td className="px-4 py-2.5 text-ink-secondary">{dateRange(r.start_date, r.end_date)}{r.half_day && ' (half)'}</td>
                      <td className="tabular px-4 py-2.5">{days(r.days)}</td>
                      <td className="max-w-xs px-4 py-2.5 text-ink-secondary">
                        <span className="line-clamp-2" title={r.reason}>{r.reason}</span>
                      </td>
                      <td className="px-4 py-2.5"><Badge tone={meta.tone}>{meta.label}</Badge></td>
                      <td className="px-4 py-2.5">
                        {r.status === 'pending' ? (
                          <DecisionButtons
                            request={r}
                            onError={setError}
                            onDone={(u) => {
                              setNotice(`${u.employee.full_name}'s ${u.leave_type.name.toLowerCase()} (${dateRange(u.start_date, u.end_date)}) was ${u.status}.`)
                              setError('')
                              list.reload()
                            }}
                          />
                        ) : (
                          <span className="text-xs text-ink-secondary" title={r.decision_note ?? undefined}>
                            {r.decided_by_name ?? (r.status === 'cancelled' ? 'Cancelled by employee' : '—')}
                          </span>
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
