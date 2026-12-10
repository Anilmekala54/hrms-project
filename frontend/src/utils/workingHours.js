/*
  Helpers for the Working hours form. The checks match the backend
  (backend/app/schemas/settings.py and services/settings_service.py),
  so most mistakes are shown before anything is sent.
*/

export const WEEKDAYS = [
  { value: 'mon', label: 'Mon', name: 'Monday' },
  { value: 'tue', label: 'Tue', name: 'Tuesday' },
  { value: 'wed', label: 'Wed', name: 'Wednesday' },
  { value: 'thu', label: 'Thu', name: 'Thursday' },
  { value: 'fri', label: 'Fri', name: 'Friday' },
  { value: 'sat', label: 'Sat', name: 'Saturday' },
  { value: 'sun', label: 'Sun', name: 'Sunday' },
]

const TIME = /^([01]\d|2[0-3]):[0-5]\d$/

/** "09:30" -> 570 minutes, or null if it isn't a valid 24-hour time */
function minutesOf(value) {
  if (!TIME.test(value)) return null
  const [h, m] = value.split(':').map(Number)
  return h * 60 + m
}

/** Length of the work day in hours, or null if the times aren't valid */
export function dayHours(start, end) {
  const a = minutesOf(start)
  const b = minutesOf(end)
  return a === null || b === null || b <= a ? null : (b - a) / 60
}

/** API values -> form values (numbers become strings for the inputs) */
export function toForm(settings) {
  return {
    work_day_start: settings.work_day_start,
    work_day_end: settings.work_day_end,
    late_grace_minutes: String(settings.late_grace_minutes),
    min_work_hours: String(settings.min_work_hours),
    weekly_off_days: [...settings.weekly_off_days],
  }
}

/** Form values -> PUT body */
export function toPayload(values) {
  return {
    work_day_start: values.work_day_start,
    work_day_end: values.work_day_end,
    late_grace_minutes: Number(values.late_grace_minutes),
    min_work_hours: Number(values.min_work_hours),
    weekly_off_days: WEEKDAYS.map((d) => d.value).filter((d) => values.weekly_off_days.includes(d)),
  }
}

/** Returns { field: message } for every problem found (empty object = OK). */
export function validateWorkingHours(values) {
  const errors = {}
  const start = minutesOf(values.work_day_start)
  const end = minutesOf(values.work_day_end)
  if (start === null) errors.work_day_start = 'Enter a start time, like 09:00.'
  if (end === null) errors.work_day_end = 'Enter an end time, like 18:00.'
  else if (start !== null && end <= start) errors.work_day_end = 'The work day must end after it starts.'
  const hours = dayHours(values.work_day_start, values.work_day_end)

  const grace = Number(values.late_grace_minutes)
  if (values.late_grace_minutes.trim() === '' || !Number.isInteger(grace) || grace < 0 || grace > 120) {
    errors.late_grace_minutes = 'Enter whole minutes from 0 to 120.'
  } else if (hours !== null && grace >= hours * 60) {
    errors.late_grace_minutes = 'The grace time must be shorter than the work day.'
  }

  const min = Number(values.min_work_hours)
  if (values.min_work_hours.trim() === '' || !Number.isFinite(min) || min <= 0 || min > 16) {
    errors.min_work_hours = 'Enter hours from 0.25 to 16.'
  } else if (Math.round(min * 4) !== min * 4) {
    errors.min_work_hours = 'Use steps of 15 minutes, e.g. 8, 7.5 or 7.75.'
  } else if (hours !== null && min > hours) {
    errors.min_work_hours = `Can't be more than the work day (${hours} hours).`
  }

  if (values.weekly_off_days.length >= 7) {
    errors.weekly_off_days = 'At least one day of the week must be a working day.'
  }
  return errors
}

/** 7.5 -> "7 h 30 min" */
export function formatHours(hours) {
  const h = Math.floor(hours)
  const m = Math.round((hours - h) * 60)
  return m ? `${h} h ${m} min` : `${h} h`
}
