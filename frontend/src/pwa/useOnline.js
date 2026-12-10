import { useSyncExternalStore } from 'react'

function subscribe(callback) {
  window.addEventListener('online', callback)
  window.addEventListener('offline', callback)
  return () => {
    window.removeEventListener('online', callback)
    window.removeEventListener('offline', callback)
  }
}

/**
 * false when the device reports no network. (true doesn't guarantee the server
 * is reachable, so actions still only count when the server confirms them.)
 */
export default function useOnline() {
  return useSyncExternalStore(subscribe, () => window.navigator.onLine)
}
