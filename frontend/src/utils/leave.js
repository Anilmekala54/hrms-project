/** Fired after a leave decision, so the sidebar's pending badge refreshes. */
export const LEAVE_CHANGED = 'hrms:leave-changed'

export const LEAVE_STATUS = {
  pending: { label: 'Pending', tone: 'warning' },
  approved: { label: 'Approved', tone: 'success' },
  rejected: { label: 'Rejected', tone: 'error' },
  cancelled: { label: 'Cancelled', tone: 'neutral' },
}

const MONTH = new Intl.DateTimeFormat('en-GB', { month: 'short' })
const parse = (iso) => {
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(y, m - 1, d)
}
const thisYear = new Date().getFullYear()

/** Design style: "1 Dec", "2–3 Dec", "30 Nov – 2 Dec" (year added when it isn't this year) */
export function dateRange(startIso, endIso) {
  const a = parse(startIso)
  const b = parse(endIso)
  const year = b.getFullYear() === thisYear ? '' : ` ${b.getFullYear()}`
  const day = (d) => `${d.getDate()} ${MONTH.format(d)}`
  if (startIso === endIso) return `${day(a)}${year}`
  if (a.getMonth() === b.getMonth() && a.getFullYear() === b.getFullYear()) {
    return `${a.getDate()}–${day(b)}${year}`
  }
  return `${day(a)} – ${day(b)}${year}`
}

/** 3 -> "3", 0.5 -> "0.5", 2.5 -> "2.5" */
export const days = (n) => (Number.isInteger(n) ? String(n) : n.toFixed(1))

/** "Casual leave" -> "Casual" (table cells in the design use the short name) */
export const shortType = (name) => name.replace(/ leave$/i, '')
