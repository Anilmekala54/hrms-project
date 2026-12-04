import api from './api'

/** params: { department_id, include_inactive } */
export async function listDesignations(params = {}) {
  const clean = Object.fromEntries(Object.entries(params).filter(([, v]) => v !== '' && v != null))
  const { data } = await api.get('/designations', { params: clean })
  return data
}

export async function createDesignation(payload) {
  const { data } = await api.post('/designations', payload)
  return data
}

export async function updateDesignation(id, payload) {
  const { data } = await api.put(`/designations/${id}`, payload)
  return data
}
