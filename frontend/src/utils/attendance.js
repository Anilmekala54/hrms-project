/*
  Attendance labels and formatting.

  The API sends times already in the company time zone, e.g. "2026-12-07T09:02:00+05:30",
  so the clock time is read straight from the text. That way everyone sees office time,
  whatever time zone their own computer is set to.
*/

export const ATTENDANCE_STATUS = {
  present: { label: 'Present', tone: 'success' },
  late: { label: 'Late', tone: 'warning' },
  early_departure: { label: 'Early departure', tone: 'warning' },
  missing_checkout: { label: 'Missing check-out', tone: 'warning' },
  absent: { label: 'Absent', tone: 'error' },
  working: { label: 'Working', tone: 'success' },
  on_break: { label: 'On break', tone: 'info' },
  not_checked_in: { label: 'Not checked in', tone: 'neutral' },
  on_leave: { label: 'On leave', tone: 'info' },
  holiday: { label: 'Holiday', tone: 'neutral' },
  weekly_off: { label: 'Weekly off', tone: 'neutral' },
  checked_out: { label: 'Complete', tone: 'info' },
}

/** "2026-12-07T09:02:00+05:30" -> "09:02" (office time) */
export function clockTime(iso) {
  return iso ? iso.slice(11, 16) : '—'
}

/** 548 -> "9h 08m" */
export function duration(minutes) {
  if (minutes == null) return '—'
  const h = Math.floor(minutes / 60)
  const m = Math.floor(minutes % 60)
  return `${h}h ${String(m).padStart(2, '0')}m`
}

/** 16320 -> "04:32:00" */
export function stopwatch(seconds) {
  const s = Math.max(0, Math.floor(seconds))
  const pad = (n) => String(n).padStart(2, '0')
  return `${pad(Math.floor(s / 3600))}:${pad(Math.floor((s % 3600) / 60))}:${pad(s % 60)}`
}

const parseDay = (iso) => {
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number)
  return new Date(y, m - 1, d)
}
const fmt = (options) => new Intl.DateTimeFormat('en-GB', options)
const SHORT_DAY = fmt({ weekday: 'short', day: 'numeric', month: 'short' })
const LONG_DAY = fmt({ weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' })
const FULL_DAY = fmt({ weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })
const MONTH = fmt({ month: 'long', year: 'numeric' })
const WEEKDAY = fmt({ weekday: 'short' })

/** "2026-12-07" -> "Mon, 7 Dec" */
export const shortDay = (iso) => SHORT_DAY.format(parseDay(iso))
/** "2026-12-07" -> "Mon, 7 Dec 2026" */
export const longDay = (iso) => LONG_DAY.format(parseDay(iso))
/** "2026-12-07" -> "Monday, 7 December 2026" */
export const fullDay = (iso) => FULL_DAY.format(parseDay(iso))
/** "2026-12" or "2026-12-07" -> "December 2026" */
export const monthName = (iso) => MONTH.format(parseDay(iso.length === 7 ? `${iso}-01` : iso))
/** "2026-12-07" -> "Mon" */
export const weekdayName = (iso) => WEEKDAY.format(parseDay(iso))

const toIso = (date) => {
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

/** Move an ISO date by whole days: addDays("2026-12-07", -1) -> "2026-12-06" */
export function addDays(iso, days) {
  const d = parseDay(iso)
  d.setDate(d.getDate() + days)
  return toIso(d)
}

/** Monday-to-Friday dates of the week containing `iso` */
export function workWeek(iso) {
  const d = parseDay(iso)
  const monday = addDays(iso, -((d.getDay() + 6) % 7))
  return [0, 1, 2, 3, 4].map((i) => addDays(monday, i))
}

/** Move a "YYYY-MM" month by n months */
export function addMonths(month, n) {
  const [y, m] = month.split('-').map(Number)
  const d = new Date(y, m - 1 + n, 1)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
}

/** "YYYY-MM" for today, in the browser's time */
export function currentMonth() {
  const now = new Date()
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`
}

/** Extra notes for a day; the same rules as the Remarks column in the Excel export. */
export function dayRemarks(day) {
  const notes = []
  if (day.holiday) notes.push(`Public holiday: ${day.holiday}`)
  if (day.leave === 'half') notes.push('Approved half-day leave')
  else if (day.leave) notes.push('Approved leave')
  if (day.is_late) notes.push('Late arrival')
  if (day.is_early_departure) notes.push('Left early')
  if (day.status === 'missing_checkout') notes.push('No check-out recorded')
  return notes.join('; ')
}
