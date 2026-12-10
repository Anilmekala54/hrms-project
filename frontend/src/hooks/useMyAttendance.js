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
  // Check in on a laptop, check out on a phone: always show the server's latest
  // state when the app is opened again, comes back to the front, or reconnects.
  useEffect(() => {
    let last = Date.now()
    const refresh = () => {
      if (document.visibilityState !== 'visible' || Date.now() - last < 2000) return  // focus + visible fire together
      last = Date.now()
      reloadToday()
    }
    const onPageShow = (event) => event.persisted && refresh()   // restored from the back/forward cache
    document.addEventListener('visibilitychange', refresh)
    window.addEventListener('focus', refresh)
    window.addEventListener('online', refresh)
    window.addEventListener('pageshow', onPageShow)
    return () => {
      document.removeEventListener('visibilitychange', refresh)
      window.removeEventListener('focus', refresh)
      window.removeEventListener('online', refresh)
      window.removeEventListener('pageshow', onPageShow)
    }
  }, [reloadToday])

  const setToday = today.setData
  const onChange = useCallback((updatedDay) => {
    setToday(updatedDay)
    reloadHistory()
  }, [setToday, reloadHistory])

  return { today, history, onChange }
}
