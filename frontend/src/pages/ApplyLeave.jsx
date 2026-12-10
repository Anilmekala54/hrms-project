import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import Alert from '../components/common/Alert'
import Button from '../components/common/Button'
import { SelectInput, TextArea, TextInput } from '../components/common/FormControls'
import FullPageSpinner from '../components/common/FullPageSpinner'
import LoadError from '../components/common/LoadError'
import PageHeader from '../components/common/PageHeader'
import { usePageTitle } from '../components/layout/PageTitle'
import useApi from '../hooks/useApi'
import { applyForLeave, getMyBalances, previewLeave } from '../services/leaveService'
import { parseApiError } from '../utils/errors'
import { days } from '../utils/leave'

const FIELD_LABELS = { leave_type_id: 'Leave type', start_date: 'Start date', end_date: 'End date', half_day: 'Half day', reason: 'Reason' }

/** Apply for Leave (design pages 21-22): form on the left, live balance on the right. */
export default function ApplyLeave() {
  usePageTitle('Apply for Leave')
  const navigate = useNavigate()
  const balances = useApi(getMyBalances)

  const [values, setValues] = useState({ leave_type_id: '', start_date: '', end_date: '', half_day: false, reason: '' })
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [preview, setPreview] = useState({ key: '', data: null, error: '' })

  const types = balances.data?.balances ?? []
  const typeId = values.leave_type_id || (types[0] ? String(types[0].leave_type.id) : '')
  const selected = types.find((b) => String(b.leave_type.id) === typeId)
  const endDate = values.half_day ? values.start_date : values.end_date

  // Ask the server what this request would use (it knows the weekly off days)
  const previewKey = typeId && values.start_date && endDate ? `${typeId}|${values.start_date}|${endDate}|${values.half_day}` : ''
  useEffect(() => {
    if (!previewKey) return
    let current = true
    const timer = setTimeout(() => {
      previewLeave({ leave_type_id: typeId, start_date: values.start_date, end_date: endDate, half_day: values.half_day })
        .then((data) => current && setPreview({ key: previewKey, data, error: '' }))
        .catch((err) => {
          if (!current) return
          const { message, fields } = parseApiError(err)
          setPreview({ key: previewKey, data: null, error: Object.values(fields)[0] || message })
        })
    }, 250)
    return () => {
      current = false
      clearTimeout(timer)
    }
  }, [previewKey]) // eslint-disable-line react-hooks/exhaustive-deps

  if (balances.loading) return <FullPageSpinner />
  if (balances.error) return <LoadError message={balances.error} onRetry={balances.reload} />

  const shownPreview = previewKey && preview.key === previewKey ? preview : null
  const calculating = Boolean(previewKey) && !shownPreview   // dates changed, server answer not back yet
  const requestDays = shownPreview?.data?.days ?? 0
  const available = shownPreview?.data?.available ?? selected?.available ?? 0

  const set = (field) => (e) => {
    const value = e.target.type === 'checkbox' ? e.target.checked : e.target.value
    setValues((v) => ({ ...v, [field]: value }))
    if (errors[field]) setErrors(({ [field]: _gone, ...rest }) => rest)
  }

  const submit = async (event) => {
    event.preventDefault()
    setFormError('')
    const found = {}
    if (!values.start_date) found.start_date = 'Choose a start date.'
    if (!endDate) found.end_date = 'Choose an end date.'
    if (values.reason.trim().length < 5) found.reason = 'Add a short reason (at least 5 characters).'
    setErrors(found)
    if (Object.keys(found).length) return

    setSubmitting(true)
    try {
      await applyForLeave({
        leave_type_id: Number(typeId),
        start_date: values.start_date,
        end_date: endDate,
        half_day: values.half_day,
        reason: values.reason.trim(),
      })
      navigate('/me/leave/history', { state: { submitted: true } })
    } catch (err) {
      const { message, fields } = parseApiError(err)
      setErrors(fields)
      const names = Object.keys(fields).map((f) => FIELD_LABELS[f] ?? f)
      setFormError(names.length && message.startsWith('Fix') ? `${message}: ${names.join(', ')}` : message)
      setSubmitting(false)
    }
  }

  const clear = () => {
    setValues({ leave_type_id: typeId, start_date: '', end_date: '', half_day: false, reason: '' })
    setErrors({})
    setFormError('')
  }

  return (
    <>
      <PageHeader title="Apply for Leave" subtitle="See your balance before you submit" />
      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        <form onSubmit={submit} noValidate className="rounded-panel border border-line bg-surface p-5 sm:p-6">
          {formError && <Alert className="mb-5">{formError}</Alert>}
          <div className="space-y-5">
            <SelectInput label="Leave type" value={typeId} onChange={set('leave_type_id')} error={errors.leave_type_id}
              options={types.map((b) => ({ value: String(b.leave_type.id), label: b.leave_type.name }))} />
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <TextInput label="Start date" required type="date" value={values.start_date} onChange={set('start_date')}
                error={errors.start_date} />
              <TextInput label="End date" required type="date" value={endDate} onChange={set('end_date')}
                disabled={values.half_day} min={values.start_date || undefined}
                hint={values.half_day ? 'Same as the start date for a half day.' : undefined} error={errors.end_date} />
            </div>
            <label className="flex items-center gap-2.5 text-sm">
              <input type="checkbox" checked={values.half_day} onChange={set('half_day')} className="size-4 accent-primary" />
              Half day (single date only)
            </label>
            {errors.half_day && <p className="-mt-3 text-xs text-error">{errors.half_day}</p>}
            <TextArea label="Reason" required rows={4} maxLength={500} value={values.reason} onChange={set('reason')}
              error={errors.reason} />
          </div>
          <div className="mt-6 flex justify-end gap-2 border-t border-line pt-5">
            <Button variant="secondary" onClick={clear} disabled={submitting}>Clear</Button>
            <Button type="submit" loading={submitting}>Submit request</Button>
          </div>
        </form>

        <aside className="rounded-panel border border-line bg-surface p-5" aria-live="polite">
          <p className="text-[13px] text-ink-secondary">{selected?.leave_type.name ?? 'Leave'} balance</p>
          <p className="mt-1">
            <span className="tabular text-[28px] font-semibold leading-9">{days(available)}</span>
            <span className="ml-1.5 text-ink-secondary">days now</span>
          </p>
          {selected?.pending > 0 && (
            <p className="text-xs text-warning">{days(selected.pending)} day(s) already requested and pending</p>
          )}
          <dl className="mt-4 space-y-2 border-t border-line pt-4 text-sm">
            <div className="flex justify-between"><dt className="text-ink-secondary">This request</dt>
              <dd className="tabular font-semibold">{calculating ? '…' : `${days(requestDays)} ${requestDays === 1 ? 'day' : 'days'}`}</dd></div>
            <div className="flex justify-between"><dt className="text-ink-secondary">Left after approval</dt>
              <dd className={`tabular font-semibold ${available - requestDays < 0 ? 'text-error' : ''}`}>
                {calculating ? '…' : `${days(available - requestDays)} days`}</dd></div>
          </dl>
          {shownPreview?.error && <p className="mt-3 text-xs text-error">{shownPreview.error}</p>}
          <p className="mt-4 text-xs text-ink-secondary">Weekends and public holidays are not counted.</p>
        </aside>
      </div>
    </>
  )
}
