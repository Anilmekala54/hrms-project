import api from './api'

/** params: { q, department_id, status, page, page_size } — empty values are skipped */
export async function listEmployees(params = {}) {
  const clean = Object.fromEntries(
    Object.entries(params).filter(([, value]) => value !== '' && value != null),
  )
  const { data } = await api.get('/employees', { params: clean })
  return data // { items, total, page, page_size, pages }
}

export async function getEmployee(id) {
  const { data } = await api.get(`/employees/${id}`)
  return data
}

export async function getNextEmployeeCode() {
  const { data } = await api.get('/employees/next-code')
  return data.employee_code
}

export async function createEmployee(payload) {
  const { data } = await api.post('/employees', payload)
  return data
}

export async function updateEmployee(id, payload) {
  const { data } = await api.put(`/employees/${id}`, payload)
  return data
}

/** Admin/HR: set a new temporary password (signs the employee out everywhere). */
export async function resetEmployeePassword(id, temporaryPassword) {
  const { data } = await api.post(`/employees/${id}/reset-password`, {
    temporary_password: temporaryPassword,
  })
  return data
}

/** Signed-in employee: update own phone and address. */
export async function updateMyContact({ phone, address }) {
  const { data } = await api.patch('/profile/contact', { phone, address })
  return data
}

export async function setEmployeeStatus(id, employmentStatus) {
  const { data } = await api.patch(`/employees/${id}/status`, {
    employment_status: employmentStatus,
  })
  return data
}
