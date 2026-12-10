import { TYPE_BY_VALUE } from './constants'
import { downloadCsv } from './csv'

/**
 * One CSV with two blocks: the department table (with a total row), then the new joiners.
 * Made in the browser from the report data; no extra API call.
 */
export function exportEmployeeCsv(data, scope) {
  const s = data.summary
  const rows = [
    ...data.departments.map((d) => [d.department, d.headcount, d.joined, d.probation, d.notice, d.deactivated]),
    [`Total (${scope})`, s.headcount, s.joined, s.probation, s.notice, s.deactivated],
    [],
    ['New joiners'],
    ['Employee code', 'Name', 'Department', 'Designation', 'Joining date', 'Employment type', 'Status'],
    ...data.joiners.map((j) => [j.employee_code, j.full_name, j.department, j.designation, j.joining_date,
      TYPE_BY_VALUE[j.employment_type]?.label ?? j.employment_type, j.employment_status]),
  ]
  downloadCsv(
    `employee-report_${data.start}_to_${data.end}.csv`,
    ['Department', 'Headcount', 'Joined in range', 'Probation', 'Notice', 'Deactivated'],
    rows,
  )
}

/** Department report as CSV: one row per department, then a total row. */
export function exportDepartmentCsv(data, scope) {
  const pct = (v) => (v == null ? '' : `${v.toFixed(1)}%`)
  const a = data.attendance.summary
  const p = data.people.summary
  downloadCsv(
    `department-report_${data.start}_to_${data.end}.csv`,
    ['Department', 'Headcount', 'Joined in range', 'Avg attendance', 'Present days', 'Absent days', 'Late',
      'Missing check-out', 'Leave days'],
    [
      ...data.rows.map((d) => [d.department, d.headcount, d.joined, pct(d.attendance_rate), d.present, d.absent,
        d.late, d.missing_checkout, d.leave]),
      [`Total (${scope})`, p.headcount, p.joined, pct(a.attendance_rate), a.present, a.absent, a.late,
        a.missing_checkout, a.leave],
    ],
  )
}
