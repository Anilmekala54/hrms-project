import api from './api'
import { filenameFromHeader, saveFile } from '../utils/download'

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

// ---- Excel downloads (admin / HR) ----

/**
 * Ask the API for a file and save it. Returns the file name that was saved.
 * The token is added by the shared `api` client, like every other request.
 */
async function downloadExcel(url, params, fallbackName) {
  try {
    const response = await api.get(url, {
      params: clean(params),
      responseType: 'blob', // the answer is a file, not JSON
      timeout: 60000, // a big month can take a few seconds to build
    })
    const filename = filenameFromHeader(response.headers['content-disposition'], fallbackName)
    saveFile(response.data, filename)
    return filename
  } catch (error) {
    // With responseType 'blob', FastAPI's JSON error ({"detail": ...}) also arrives
    // as a Blob. Turn it back into JSON so parseApiError() can show the real message.
    const data = error.response?.data
    if (data instanceof Blob) {
      try {
        error.response.data = JSON.parse(await data.text())
      } catch {
        error.response.data = null
      }
    }
    throw error
  }
}

/** Everyone's month: { month: 'YYYY-MM', department_id?: number } */
export function exportMonthlyExcel({ month, department_id } = {}) {
  return downloadExcel('/attendance/monthly/export', { month, department_id }, `attendance_${month}.xlsx`)
}

/** One employee's month (works for deactivated employees too) */
export function exportEmployeeMonthExcel(employeeId, month) {
  return downloadExcel(`/attendance/employees/${employeeId}/export`, { month }, `attendance_${employeeId}_${month}.xlsx`)
}

/** One employee's month for Admin/HR: { month, employee, summary, days }. No month = this month. */
export async function getEmployeeMonth(employeeId, params = {}) {
  const { data } = await api.get(`/attendance/employees/${employeeId}`, { params: clean(params) })
  return data
}
