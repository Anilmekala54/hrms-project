import api from './api'

const clean = (params) =>
  Object.fromEntries(Object.entries(params).filter(([, v]) => v !== '' && v != null))

// ---- the signed-in employee ----

export async function getMyToday() {
  const { data } = await api.get('/attendance/me/today')
  return data
}

/** action: 'check-in' | 'check-out' | 'break/start' | 'break/end' -> the updated day */
export async function attendanceAction(action) {
  const { data } = await api.post(`/attendance/me/${action}`)
  return data
}

/** { month: 'YYYY-MM' } or { start: 'YYYY-MM-DD', end: 'YYYY-MM-DD' } */
export async function getMyHistory(params = {}) {
  const { data } = await api.get('/attendance/me/history', { params: clean(params) })
  return data // { start, end, timezone, summary, days }
}

// ---- admin / HR ----

export async function getDailyAttendance(params = {}) {
  const { data } = await api.get('/attendance/daily', { params: clean(params) })
  return data // { date, is_working_day, counts, total, rows }
}

export async function getMonthlyAttendance(params = {}) {
  const { data } = await api.get('/attendance/monthly', { params: clean(params) })
  return data // { start, end, working_days_so_far, rows }
}
