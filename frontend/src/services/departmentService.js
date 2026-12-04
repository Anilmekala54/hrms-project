import api from './api'

export async function listDepartments() {
  const { data } = await api.get('/departments')
  return data
}

export async function createDepartment(payload) {
  const { data } = await api.post('/departments', payload)
  return data
}
