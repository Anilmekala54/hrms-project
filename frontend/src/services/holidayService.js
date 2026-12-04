import api from './api'

/** Default range: 1 Jan this year to 31 Dec next year. -> { start, end, today, items } */
export async function listHolidays() {
  const { data } = await api.get('/holidays')
  return data
}

export async function createHoliday(payload) {
  const { data } = await api.post('/holidays', payload)
  return data
}

export async function updateHoliday(id, payload) {
  const { data } = await api.put(`/holidays/${id}`, payload)
  return data
}

export async function deleteHoliday(id) {
  await api.delete(`/holidays/${id}`)
}
