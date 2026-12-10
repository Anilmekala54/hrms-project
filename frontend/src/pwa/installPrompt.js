import { useSyncExternalStore } from 'react'

/*
  "Install HRMS app" support.

  Android / desktop Chrome and Edge fire `beforeinstallprompt` once, early, when
  the app can be installed. We keep that event (this file is imported from
  main.jsx so the listener exists before it fires) and show our own quiet
  "Install HRMS app" option instead of the browser's banner. Nothing pops up
  by itself.

  iPhone / iPad have no install event: Safari users add the app with
  Share -> Add to Home Screen, so we show those steps instead of a button.
*/

let deferredPrompt = null
let installedNow = false
let iosStepsOpen = false          // the "Add to Home Screen" help dialog
const listeners = new Set()
const notify = () => listeners.forEach((listener) => listener())

const standaloneQuery = window.matchMedia?.('(display-mode: standalone)')

/** Already running as the installed app? */
export function isStandalone() {
  return Boolean(standaloneQuery?.matches || window.navigator.standalone === true)
}

/** iPhone or iPad (iPadOS reports itself as a Mac with a touch screen). */
export function isIos() {
  const ua = window.navigator.userAgent
  return /iphone|ipad|ipod/i.test(ua) || (/Macintosh/.test(ua) && window.navigator.maxTouchPoints > 1)
}

window.addEventListener('beforeinstallprompt', (event) => {
  event.preventDefault()          // no automatic browser banner
  deferredPrompt = event
  notify()
})
window.addEventListener('appinstalled', () => {
  deferredPrompt = null
  installedNow = true
  notify()
})
standaloneQuery?.addEventListener?.('change', notify)

let snapshot = null
function getSnapshot() {
  const next = {
    canPrompt: Boolean(deferredPrompt),
    installed: installedNow || isStandalone(),
    ios: isIos(),
    iosStepsOpen,
  }
  if (!snapshot || Object.keys(next).some((key) => next[key] !== snapshot[key])) snapshot = next
  return snapshot
}

function subscribe(listener) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

/** { canPrompt, installed, ios, iosStepsOpen, available }: available = an install option makes sense here. */
export function useInstallState() {
  const state = useSyncExternalStore(subscribe, getSnapshot)
  return { ...state, available: !state.installed && (state.canPrompt || state.ios) }
}

/** Show the browser's own install dialog. Returns 'accepted', 'dismissed' or 'unavailable'. */
export async function promptInstall() {
  const event = deferredPrompt
  if (!event) return 'unavailable'
  deferredPrompt = null           // an event can only be used once
  notify()
  await event.prompt()
  const { outcome } = await event.userChoice
  return outcome
}

/** What the "Install HRMS app" option does on this device. */
export async function requestInstall() {
  if (isIos()) {
    iosStepsOpen = true
    notify()
    return 'instructions'
  }
  return promptInstall()          // 'dismissed' is fine: the option stays for later
}

export function closeIosSteps() {
  iosStepsOpen = false
  notify()
}
