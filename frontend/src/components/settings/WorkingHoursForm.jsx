import { Lock, Save } from 'lucide-react'
import { useState } from 'react'
import { updateWorkingHours } from '../../services/settingsService'
import { parseApiError } from '../../utils/errors'
import { formatDateTime } from '../../utils/format'
import {
  WEEKDAYS, dayHours, formatHours, toForm, toPayload, validateWorkingHours,
} from '../../utils/workingHours'
import Alert from '../common/Alert'
import Button from '../common/Button'
import { TextInput } from '../common/FormControls'
import Panel from '../common/Panel'

/**
 * Working hours and attendance policy.
 * Admin can edit and save; HR sees the same values read-only.
 * Remount (change `key`) after a save so the form starts from the saved values.
 */
export default function WorkingHoursForm({ settings, canEdit, onSaved }) {
  const initial = toForm(settings)
  const [values, setValues] = useState(initial)
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)

  const changed = JSON.stringify(toPayload(values)) !== JSON.stringify(toPayload(initial))
  const hours = dayHours(values.work_day_start, values.work_day_end)
  const workingDays = WEEKDAYS.filter((d) => !values.weekly_off_days.includes(d.value))

  const clearError = (field) => {
    if (errors[field]) setErrors(({ [field]: _gone, ...rest }) => rest)
  }
  const set = (field) => (e) => {
    setValues((v) => ({ ...v, [field]: e.target.value }))
    clearError(field)
  }
  const toggleDay = (day) => {
    setValues((v) => ({
      ...v,
      weekly_off_days: v.weekly_off_days.includes(day)
        ? v.weekly_off_days.filter((d) => d !== day)
        : [...v.weekly_off_days, day],
    }))
    clearError('weekly_off_days')
  }

  const submit = async (event) => {
    event.preventDefault()
    const found = validateWorkingHours(values)
    setErrors(found)
    setFormError('')
    if (Object.keys(found).length) return

    setSaving(true)
    try {
      onSaved(await updateWorkingHours(toPayload(values)))
    } catch (err) {
      const { message, fields } = parseApiError(err)
      setErrors(fields)
      setFormError(Object.keys(fields).length ? '' : message)
    } finally {
      setSaving(false)
    }
  }

  const reset = () => {
    setValues(initial)
    setErrors({})
    setFormError('')
  }

  return (
    <Panel
      title="Working hours"
      subtitle="Office timings and attendance rules used for late marks, short days and absences."
      action={!canEdit && (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-line px-2.5 py-1 text-xs text-ink-secondary">
          <Lock size={12} aria-hidden="true" /> View only
        </span>
      )}
    >
      <form onSubmit={submit} noValidate className="space-y-6">
        {formError && <Alert>{formError}</Alert>}
        {!canEdit && (
          <Alert tone="info">Only Admin can change these settings. Contact your Admin if something needs to change.</Alert>
        )}

        <fieldset disabled={!canEdit || saving} className="space-y-6">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <TextInput label="Company timezone" value={settings.timezone} disabled
              hint="Set on the server. Ask your developer to change it." />
            <div className="hidden sm:block" />
            <TextInput label="Work day starts" required type="time" value={values.work_day_start}
              onChange={set('work_day_start')} error={errors.work_day_start} hint="24-hour time" />
            <TextInput label="Work day ends" required type="time" value={values.work_day_end}
              onChange={set('work_day_end')} error={errors.work_day_end}
              hint={hours ? `Work day length: ${formatHours(hours)}` : '24-hour time'} />
            <TextInput label="Late grace (minutes)" required type="number" inputMode="numeric" min={0} max={120} step={1}
              value={values.late_grace_minutes} onChange={set('late_grace_minutes')} error={errors.late_grace_minutes}
              hint={lateHint(values)} />
            <TextInput label="Minimum work hours" required type="number" inputMode="decimal" min={0.25} max={16} step={0.25}
              value={values.min_work_hours} onChange={set('min_work_hours')} error={errors.min_work_hours}
              hint="A day with fewer hours counts as a short day. Steps of 15 minutes, e.g. 8 or 7.5." />
          </div>

          <div>
            <p id="off-days-label" className="mb-1.5 text-[13px] font-medium text-ink">
              Weekly off days
            </p>
            <div role="group" aria-labelledby="off-days-label" className="flex flex-wrap gap-2">
              {WEEKDAYS.map((day) => {
                const off = values.weekly_off_days.includes(day.value)
                return (
                  <button key={day.value} type="button" aria-pressed={off} title={day.name}
                    onClick={() => toggleDay(day.value)}
                    className={[
                      'h-9 w-14 rounded-control border text-[13px] font-medium transition-colors',
                      'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary',
                      'disabled:cursor-not-allowed',
                      off ? 'border-ink bg-ink text-white' : 'border-line-strong bg-surface text-ink hover:bg-page',
                      !canEdit && !off ? 'text-muted' : '',
                    ].join(' ')}>
                    {day.label}
                  </button>
                )
              })}
            </div>
            {errors.weekly_off_days ? (
              <p className="mt-1.5 text-xs text-error">{errors.weekly_off_days}</p>
            ) : (
              <p className="mt-1.5 text-xs text-muted">
                {canEdit && 'Dark days are off. Click a day to change it. '}
                Working days: {workingDays.map((d) => d.label).join(', ') || 'none'}.
              </p>
            )}
          </div>
        </fieldset>

        {canEdit && changed && (
          <Alert tone="info" title="Before you save">
            New rules apply from the next check-in. Late marks already saved do not change.
            Short days and weekly off days are worked out when a report is opened, so
            <strong> past days in reports can change</strong> (for example, a past Saturday becomes an absence
            if Saturday is no longer an off day).
          </Alert>
        )}

        <div className="flex flex-col-reverse gap-3 border-t border-line pt-4 sm:flex-row sm:items-center sm:justify-between">
          <p className="text-xs text-ink-secondary">
            {settings.updated_at
              ? <>Last updated {formatDateTime(asUtc(settings.updated_at))} by {settings.updated_by_name || 'a removed user'}</>
              : 'Using the default values. Nobody has changed them yet.'}
          </p>
          {canEdit && (
            <div className="flex flex-wrap gap-2">
              <Button variant="secondary" onClick={reset} disabled={!changed || saving}>Discard changes</Button>
              <Button type="submit" icon={Save} loading={saving} disabled={!changed}>Save changes</Button>
            </div>
          )}
        </div>
      </form>
    </Panel>
  )
}

/** The API sends UTC times without a zone ("2026-12-05T10:00:00"); mark them as UTC so the browser shows local time. */
function asUtc(value) {
  return /(Z|[+-]\d\d:\d\d)$/.test(value) ? value : `${value}Z`
}

/** "Check-in after 09:15 is late" */
function lateHint(values) {
  const grace = Number(values.late_grace_minutes)
  const match = /^(\d{2}):(\d{2})$/.exec(values.work_day_start)
  if (!match || !Number.isInteger(grace) || grace < 0) return 'Minutes after the start time before a check-in is late.'
  const total = Number(match[1]) * 60 + Number(match[2]) + grace
  if (total >= 24 * 60) return 'Minutes after the start time before a check-in is late.'
  const pad = (n) => String(n).padStart(2, '0')
  return `Check-in after ${pad(Math.floor(total / 60))}:${pad(total % 60)} is late.`
}
