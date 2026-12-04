import api from './api'

const clean = (params) =>
  Object.fromEntries(Object.entries(params).filter(([, v]) => v !== '' && v != null))

export async function getLeaveTypes() {
  const { data } = await api.get('/leave/types')
  return data
}

// ---- the signed-in employee ----

export async function getMyBalances() {
  const { data } = await api.get('/leave/me/balances')
  return data // { year, balances: [{ leave_type, allowance, used, pending, available }] }
}

/** { leave_type_id, start_date, end_date, half_day } -> { days, available, left_after } */
export async function previewLeave(params) {
  const { data } = await api.get('/leave/me/preview', { params: clean(params) })
  return data
}

export async function getMyLeaveRequests() {
  const { data } = await api.get('/leave/me/requests')
  return data
}

export async function applyForLeave(payload) {
  const { data } = await api.post('/leave/me/requests', payload)
  return data
}

export async function cancelLeaveRequest(id) {
  const { data } = await api.post(`/leave/me/requests/${id}/cancel`)
  return data
}

// ---- admin / HR ----

/** { status, department_id } -> { counts, total, items } */
export async function getLeaveRequests(params = {}) {
  const { data } = await api.get('/leave/requests', { params: clean(params) })
  return data
}

export async function getPendingLeaveCount() {
  const { data } = await api.get('/leave/pending-count')
  return data.pending
}

export async function decideLeave(id, approve, note) {
  const { data } = await api.post(`/leave/requests/${id}/${approve ? 'approve' : 'reject'}`, note ? { note } : undefined)
  return data
}
