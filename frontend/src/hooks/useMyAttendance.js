import { useCallback, useEffect } from 'react'
import { getMyHistory, getMyToday } from '../services/attendanceService'
import { addDays, workWeek } from '../utils/attendance'
import useApi from './useApi'

/**
 * Today's attendance plus recent days for the signed-in employee.
 * Re-reads from the server after every check-in/out/break, and whenever the
 * browser tab becomes visible again, so the clock never drifts from the server.
 */
export default function useMyAttendance({ withHistory = true } = {}) {
  const today = useApi(getMyToday)
  const date = today.data?.date
  // Enough days for "This week" (from Monday) and "Recent attendance" (last two weeks)
  const history = useApi(
    () => (withHistory && date
      ? getMyHistory({ start: [workWeek(date)[0], addDays(date, -13)].sort()[0], end: date })
      : Promise.resolve(null)),
    [withHistory, date],
  )

  const reloadToday = today.reload
  const reloadHistory = history.reload
  useEffect(() => {
    const onVisible = () => document.visibilityState === 'visible' && reloadToday()
    document.addEventListener('visibilitychange', onVisible)
    return () => document.removeEventListener('visibilitychange', onVisible)
  }, [reloadToday])

  const setToday = today.setData
  const onChange = useCallback((updatedDay) => {
    setToday(updatedDay)
    reloadHistory()
  }, [setToday, reloadHistory])

  return { today, history, onChange }
}
