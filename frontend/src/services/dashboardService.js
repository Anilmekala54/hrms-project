import api from './api'

export async function getAdminDashboard() {
  const { data } = await api.get('/dashboard/admin')
  return data // { stats, departments, recent_employees }
}

export async function getEmployeeDashboard() {
  const { data } = await api.get('/dashboard/employee')
  return data // { greeting_name, profile }
}
