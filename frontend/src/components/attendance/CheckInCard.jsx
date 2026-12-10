import { Check, Coffee, LogIn, LogOut, Play } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import useOnline from '../../pwa/useOnline'
import { attendanceAction } from '../../services/attendanceService'
import { ATTENDANCE_STATUS, clockTime, duration, stopwatch } from '../../utils/attendance'
import { parseApiError } from '../../utils/errors'
import Alert from '../common/Alert'
import Badge from '../common/Badge'
import Button from '../common/Button'

/**
 * Check-in card (design pages 17-19). The server decides every time; this card only
 * shows them and keeps the clock ticking between refreshes.
 *   day      — response of GET /attendance/me/today
 *   onChange — called with the updated day after an action
 */
export default function CheckInCard({ day, onChange }) {
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const elapsed = useElapsedSince(day)
  const online = useOnline()
  const sending = useRef(false)   // blocks a second tap before the first answer arrives

  const working = day.status === 'working'
  const onBreak = day.status === 'on_break'
  const done = day.status === 'checked_out'
  const notIn = !day.check_in_at

  // Live values: worked time runs while working; break time runs while on a break
  const workedSeconds = day.worked_seconds + (working ? elapsed : 0)
  const breakSeconds = day.break_seconds + (onBreak ? elapsed : 0)

  // Only the server's answer changes what is shown: nothing is saved or shown as
  // done unless the API confirms it (no offline queue).
  const run = async (action) => {
    if (sending.current || !navigator.onLine) return
    sending.current = true
    setBusy(action)
    setError('')
    try {
      onChange(await attendanceAction(action))
    } catch (err) {
      setError(parseApiError(err).message)
    } finally {
      sending.current = false
      setBusy('')
    }
  }
  const blocked = !!busy || !online

  const { rules } = day
  const statusLine = done
    ? { icon: <Check size={16} />, text: 'Checked out · day complete', className: 'text-info' }
    : onBreak
      ? { dot: 'bg-info', text: `On break since ${clockTime(day.on_break_since)}`, className: 'text-info' }
      : working
        ? { dot: 'bg-success', text: 'Checked in · working', className: 'text-success' }
        : day.status === 'holiday'
          ? { dot: 'bg-muted', text: `Holiday today: ${day.holiday}`, className: 'text-ink' }
          : day.status === 'on_leave'
          ? { dot: 'bg-info', text: `On leave today${day.leave === 'half' ? ' (half day)' : ''}`, className: 'text-info' }
          : { dot: 'bg-muted', text: day.status === 'weekly_off' ? 'Weekly off today' : 'Not checked in', className: 'text-ink' }

  const todayBadge = done
    ? ATTENDANCE_STATUS.checked_out
    : notIn
      ? (ATTENDANCE_STATUS[day.status] && ['weekly_off', 'on_leave', 'holiday'].includes(day.status)
        ? ATTENDANCE_STATUS[day.status]
        : { label: 'Not started', tone: 'neutral' })
      : ATTENDANCE_STATUS[day.status]

  return (
    <section className="grid grid-cols-1 overflow-hidden rounded-panel border border-line bg-surface md:grid-cols-[minmax(0,1fr)_minmax(0,0.9fr)]">
      {/* Left: status, clock and buttons */}
      <div className="p-5 sm:p-7">
        <p className={`flex items-center gap-2 text-sm font-medium ${statusLine.className}`}>
          {statusLine.icon ?? <span className={`size-2 rounded-full ${statusLine.dot}`} aria-hidden="true" />}
          {statusLine.text}
        </p>
        <p className="mt-4 text-[13px] text-ink-secondary">
          {done ? 'Total working duration' : working || onBreak ? 'Working duration so far' : 'Working duration'}
        </p>
        <p className="tabular mt-1 text-4xl font-semibold tracking-tight sm:text-5xl" aria-live="off">
          {stopwatch(workedSeconds)}
        </p>

        <div className="mt-5 flex flex-wrap items-center gap-3">
          {notIn && <Button icon={LogIn} loading={busy === 'check-in'} disabled={blocked} onClick={() => run('check-in')}>Check in</Button>}
          {working && (
            <>
              <Button variant="secondary" icon={Coffee} loading={busy === 'break/start'} disabled={blocked} onClick={() => run('break/start')}>Start break</Button>
              <Button variant="dark" icon={LogOut} loading={busy === 'check-out'} disabled={blocked} onClick={() => run('check-out')}>Check out</Button>
            </>
          )}
          {onBreak && (
            <>
              <Button icon={Play} loading={busy === 'break/end'} disabled={blocked} onClick={() => run('break/end')}>End break</Button>
              <Button variant="dark" icon={LogOut} loading={busy === 'check-out'} disabled={blocked} onClick={() => run('check-out')}>Check out</Button>
            </>
          )}
          {done && <Button disabled>Checked out</Button>}
          <p className="max-w-xs text-[13px] text-ink-secondary">
            {notIn && (['weekly_off', 'on_leave', 'holiday'].includes(day.status)
              ? 'Working today anyway? You can still check in.'
              : `Start your day. Your time is recorded when you check in. Work starts at ${rules.work_day_start}.`)}
            {working && 'Remember to check out when you finish for the day. Breaks are not counted as working time.'}
            {onBreak && `Break time today: ${duration(Math.floor(breakSeconds / 60))}. The working clock is paused.`}
            {done && 'See you tomorrow. Your day is saved.'}
          </p>
        </div>
        {!online && !done && (
          <Alert tone="info" className="mt-4">
            You&apos;re offline. Connect to the internet to check in, take a break or check out.
            Nothing is recorded until the server confirms it.
          </Alert>
        )}
        {error && <Alert className="mt-4">{error}</Alert>}
      </div>

      {/* Right: 2 x 2 facts */}
      <dl className="grid grid-cols-2 border-t border-line md:border-t-0 md:border-l">
        <Fact label="Check-in" value={clockTime(day.check_in_at)}
          note={day.is_late ? <Badge tone="warning">Late</Badge> : null} />
        <Fact label="Check-out" value={clockTime(day.check_out_at)} className="border-l border-line" />
        <Fact label="Working hours" value={duration(Math.floor(workedSeconds / 60))} className="border-t border-line"
          note={breakSeconds >= 60 ? <span className="text-xs text-ink-secondary">{duration(Math.floor(breakSeconds / 60))} break</span> : null} />
        <Fact label="Today" className="border-t border-l border-line"
          value={<Badge tone={todayBadge.tone}>{todayBadge.label}</Badge>}
          note={day.is_early_departure ? <Badge tone="warning">Early departure</Badge> : null} />
      </dl>
    </section>
  )
}

function Fact({ label, value, note, className = '' }) {
  return (
    <div className={`p-5 ${className}`}>
      <dt className="text-[13px] text-ink-secondary">{label}</dt>
      <dd className="tabular mt-1.5 text-xl font-semibold">{value}</dd>
      {note && <dd className="mt-1">{note}</dd>}
    </div>
  )
}

/**
 * Seconds since this day's data arrived, ticking once a second while the clock runs.
 * Each tick remembers which `day` it belongs to, so new server data starts again from 0.
 */
function useElapsedSince(day) {
  const running = day.status === 'working' || day.status === 'on_break'
  const [tick, setTick] = useState({ day: null, seconds: 0 })

  useEffect(() => {
    if (!running) return
    const startedAt = Date.now()
    const timer = setInterval(() => {
      setTick({ day, seconds: Math.floor((Date.now() - startedAt) / 1000) })
    }, 1000)
    return () => clearInterval(timer)
  }, [day, running])

  return running && tick.day === day ? tick.seconds : 0
}
