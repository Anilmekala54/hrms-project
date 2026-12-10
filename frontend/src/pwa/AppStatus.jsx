import { RefreshCw, WifiOff } from 'lucide-react'
import { useState } from 'react'
import { useRegisterSW } from 'virtual:pwa-register/react'
import Button from '../components/common/Button'
import useOnline from './useOnline'

const UPDATE_CHECK_MS = 60 * 60 * 1000   // look for a new version every hour

/**
 * Bottom-of-screen notices for the installed app:
 *  - "You're offline" while there is no connection
 *  - "A new version is available" after a deployment
 *
 * Updates never install by themselves. The user presses Refresh when ready,
 * so a check-in or a half-filled form is never interrupted. Until then the old
 * version keeps working with its own files (they stay in the cache).
 */
export default function AppStatus() {
  const online = useOnline()
  const [refreshing, setRefreshing] = useState(false)
  const {
    needRefresh: [needRefresh, setNeedRefresh],
    updateServiceWorker,
  } = useRegisterSW({
    onRegisteredSW(_url, registration) {
      if (!registration) return
      setInterval(() => {
        if (navigator.onLine && document.visibilityState === 'visible' && !registration.installing) {
          registration.update().catch(() => {})
        }
      }, UPDATE_CHECK_MS)
    },
  })

  const refresh = () => {
    setRefreshing(true)
    updateServiceWorker(true)   // activates the new version, then reloads once
  }

  if (online && !needRefresh) return null

  return (
    <div className="pointer-events-none fixed inset-x-0 bottom-0 z-50 flex flex-col items-center gap-2 px-3 pb-[calc(0.75rem+env(safe-area-inset-bottom))]">
      {!online && (
        <div role="status" className="pointer-events-auto flex w-full max-w-md items-start gap-3 rounded-panel bg-ink px-4 py-3 text-[13px] text-white shadow-lg">
          <WifiOff size={18} className="mt-px shrink-0" aria-hidden="true" />
          <p>
            <strong className="font-semibold">You&apos;re offline.</strong> An internet connection is needed to
            check in, check out or save anything. Nothing is saved until you&apos;re back online.
          </p>
        </div>
      )}
      {needRefresh && (
        <div role="status" className="pointer-events-auto flex w-full max-w-md flex-wrap items-center gap-3 rounded-panel border border-line bg-surface px-4 py-3 text-[13px] shadow-lg">
          <RefreshCw size={18} className="shrink-0 text-primary" aria-hidden="true" />
          <p className="min-w-0 flex-1">
            <strong className="font-semibold">A new version of HRMS is available.</strong> Finish what you&apos;re doing, then refresh.
          </p>
          <div className="flex gap-2">
            <Button size="sm" variant="secondary" onClick={() => setNeedRefresh(false)} disabled={refreshing}>Later</Button>
            <Button size="sm" loading={refreshing} onClick={refresh} disabled={!online}>Refresh</Button>
          </div>
        </div>
      )}
    </div>
  )
}
