const DATE_FORMAT = new Intl.DateTimeFormat('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })
const LONG_DATE_FORMAT = new Intl.DateTimeFormat('en-GB', {
  weekday: 'long', day: 'numeric', month: 'long', year: 'numeric',
})
const DATE_TIME_FORMAT = new Intl.DateTimeFormat('en-GB', {
  day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit',
})

/** "2023-06-12" -> "12 Jun 2023". Date-only strings are read as local dates (no timezone shift). */
export function formatDate(value) {
  if (!value) return '—'
  const [y, m, d] = String(value).slice(0, 10).split('-').map(Number)
  return DATE_FORMAT.format(new Date(y, m - 1, d))
}

export function formatDateTime(value) {
  if (!value) return 'Never'
  return DATE_TIME_FORMAT.format(new Date(value))
}

/** "Friday, 4 December 2026" */
export function formatLongDate(date = new Date()) {
  return LONG_DATE_FORMAT.format(date)
}

/** "Rohan Mehta" -> "RM" */
export function initials(name = '') {
  return name
    .split(/[\s@.]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('')
}

export function greeting(date = new Date()) {
  const hour = date.getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 17) return 'Good afternoon'
  return 'Good evening'
}

export function percent(part, whole) {
  if (!whole) return '0%'
  return `${((part / whole) * 100).toFixed(1)}%`
}

/** Today's date as "YYYY-MM-DD" in local time, for <input type="date"> */
export function todayIso() {
  const now = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}
