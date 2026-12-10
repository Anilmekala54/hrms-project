import api from './api'

const clean = (params) =>
  Object.fromEntries(Object.entries(params).filter(([, v]) => v !== '' && v != null))

/**
 * Attendance report (Admin/HR): { start, end, working_days, summary, departments }
 * params: { start: 'YYYY-MM-DD', end: 'YYYY-MM-DD', department_id } (no dates = this month)
 */
export async function getAttendanceReport(params = {}) {
  const { data } = await api.get('/reports/attendance', { params: clean(params) })
  return data
}

/**
 * Employee report (Admin/HR, read-only): { start, end, summary, by_type, departments, joiners }
 * Same params as the attendance report.
 */
export async function getEmployeeReport(params = {}) {
  const { data } = await api.get('/reports/employees', { params: clean(params) })
  return data
}

/**
 * Department report: the attendance and employee reports loaded together and joined
 * into one row per department. No extra API: both endpoints already group by department.
 */
export async function getDepartmentReport(params = {}) {
  const [attendance, people] = await Promise.all([getAttendanceReport(params), getEmployeeReport(params)])
  const zeroAttendance = { attendance_rate: null, present: 0, absent: 0, late: 0, missing_checkout: 0, leave: 0 }
  const byId = new Map()
  // Departments with current employees (headcount) or attendance days in the range
  for (const p of people.departments) {
    if (p.headcount > 0) byId.set(p.department_id, { ...zeroAttendance, ...p })
  }
  for (const a of attendance.departments) {
    byId.set(a.department_id, { headcount: 0, joined: 0, ...byId.get(a.department_id), ...a })
  }
  const rows = [...byId.values()].sort((x, y) => x.department.localeCompare(y.department))
  return { start: attendance.start, end: attendance.end, working_days: attendance.working_days, attendance, people, rows }
}
