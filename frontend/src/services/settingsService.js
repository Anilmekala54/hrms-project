import api from './api'

/** Working hours and attendance policy (Admin and HR can view).
 *  -> { timezone, work_day_start, work_day_end, late_grace_minutes, min_work_hours,
 *       weekly_off_days, updated_at, updated_by_name } */
export async function getWorkingHours() {
  const { data } = await api.get('/settings/working-hours')
  return data
}

/** Save new rules (Admin only; HR gets 403). Returns the saved settings. */
export async function updateWorkingHours(payload) {
  const { data } = await api.put('/settings/working-hours', payload)
  return data
}
