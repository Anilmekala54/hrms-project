import { Pencil, Plus, Sun, Trash2 } from 'lucide-react'
import { useState } from 'react'
import Alert from '../components/common/Alert'
import Badge from '../components/common/Badge'
import Button from '../components/common/Button'
import EmptyState from '../components/common/EmptyState'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import Modal from '../components/common/Modal'
import PageHeader from '../components/common/PageHeader'
import HolidayDialog from '../components/holidays/HolidayDialog'
import { usePageTitle } from '../components/layout/PageTitle'
import { useAuth } from '../context/useAuth'
import useApi from '../hooks/useApi'
import { deleteHoliday, listHolidays } from '../services/holidayService'
import { HOLIDAY_TYPES, isStaff } from '../utils/constants'
import { parseApiError } from '../utils/errors'
import { formatDate } from '../utils/format'

const th = 'px-4 py-2.5 text-left text-xs font-medium text-ink-secondary'
const WEEKDAY = new Intl.DateTimeFormat('en-GB', { weekday: 'long' })
const weekday = (iso) => {
  const [y, m, d] = iso.split('-').map(Number)
  return WEEKDAY.format(new Date(y, m - 1, d))
}
const TYPE = Object.fromEntries(HOLIDAY_TYPES.map((t) => [t.value, t]))

/** Holidays (design page 13). Everyone sees the calendar; Admin/HR can change it. */
export default function Holidays() {
  usePageTitle('Holidays')
  const { user } = useAuth()
  const canEdit = isStaff(user)
  const list = useApi(listHolidays)
  const [dialog, setDialog] = useState(null)      // null | { holiday? }
  const [removing, setRemoving] = useState(null)  // holiday to delete
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (list.loading && !list.data) return <FullPageSpinner />
  if (list.error) return <LoadError message={list.error} onRetry={list.reload} />

  const { items, today } = list.data

  const remove = async () => {
    setBusy(true)
    setError('')
    try {
      await deleteHoliday(removing.id)
      setNotice(`${removing.name} was removed.`)
      setRemoving(null)
      list.reload()
    } catch (err) {
      setError(parseApiError(err).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <PageHeader
        title="Holidays"
        subtitle={`Company holidays, ${list.data.start.slice(0, 4)}–${list.data.end.slice(0, 4)}`}
        actions={canEdit && <Button icon={Plus} onClick={() => setDialog({})}>Add holiday</Button>}
      />
      {notice && <Alert tone="success" className="mb-4">{notice}</Alert>}
      {error && <Alert className="mb-4">{error}</Alert>}

      <div className="rounded-panel border border-line bg-surface">
        {items.length === 0 ? (
          <EmptyState icon={Sun} title="No holidays added yet"
            action={canEdit && <Button icon={Plus} onClick={() => setDialog({})}>Add holiday</Button>}>
            {canEdit ? 'Add your company holidays so they are left out of leave and attendance.' : 'Holidays added by HR appear here.'}
          </EmptyState>
        ) : (
          <div className="relative overflow-x-auto">
            <table className="w-full min-w-140 text-[13px]">
              <thead className="bg-page">
                <tr className="border-b border-line">
                  <th className={th}>Date</th>
                  <th className={th}>Day</th>
                  <th className={th}>Holiday</th>
                  <th className={th}>Type</th>
                  {canEdit && <th className={th}><span className="sr-only">Actions</span></th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {items.map((h) => {
                  const past = h.date < today
                  return (
                    <tr key={h.id} className={`h-11 ${past ? 'text-muted' : ''}`}>
                      <td className="tabular px-4 py-2.5">{formatDate(h.date)}</td>
                      <td className={`px-4 py-2.5 ${past ? '' : 'text-ink-secondary'}`}>{weekday(h.date)}</td>
                      <td className="px-4 py-2.5 text-sm font-medium">
                        {h.name}
                        {h.date === today && <Badge tone="primary" className="ml-2">Today</Badge>}
                      </td>
                      <td className="px-4 py-2.5"><Badge tone={TYPE[h.type].tone}>{TYPE[h.type].label}</Badge></td>
                      {canEdit && (
                        <td className="px-2 py-1 text-right whitespace-nowrap">
                          <button type="button" onClick={() => setDialog({ holiday: h })} aria-label={`Edit ${h.name}`}
                            className="rounded-control p-1.5 text-muted hover:bg-page hover:text-ink"><Pencil size={16} /></button>
                          <button type="button" onClick={() => setRemoving(h)} aria-label={`Delete ${h.name}`}
                            className="rounded-control p-1.5 text-muted hover:bg-error-tint hover:text-error"><Trash2 size={16} /></button>
                        </td>
                      )}
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
      <p className="mt-4 text-[13px] text-ink-secondary">
        Public holidays are excluded when leave days are counted, and nobody is marked absent on them.
        Optional holidays are working days: take them as leave. Add location-specific holidays once locations are confirmed.
      </p>

      {dialog && (
        <HolidayDialog
          holiday={dialog.holiday}
          onClose={() => setDialog(null)}
          onSaved={(saved, isNew) => {
            setNotice(`${saved.name} (${formatDate(saved.date)}) was ${isNew ? 'added' : 'updated'}.`)
            list.reload()
          }}
        />
      )}
      {removing && (
        <Modal
          open
          onClose={() => setRemoving(null)}
          title="Remove holiday?"
          footer={
            <>
              <Button variant="secondary" onClick={() => setRemoving(null)} disabled={busy}>Cancel</Button>
              <Button variant="danger" loading={busy} onClick={remove}>Remove</Button>
            </>
          }
        >
          <p className="text-ink-secondary">
            <strong className="text-ink">{removing.name}</strong> on {formatDate(removing.date)} will become a normal working day.
            Leave requests covering it are recounted.
          </p>
        </Modal>
      )}
    </>
  )
}
