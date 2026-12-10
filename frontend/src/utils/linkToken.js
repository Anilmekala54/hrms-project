/*
  Links in account emails look like  /reset-password#token=abc...
  The part after "#" is never sent to any server, so the token stays out of
  web-server logs and Referer headers. We read it once, then remove it from the
  address bar so it isn't kept in history or shown in screenshots.
*/

export function readLinkToken() {
  const params = new URLSearchParams(window.location.hash.slice(1))
  return params.get('token') || ''
}

export function clearLinkToken() {
  if (window.location.hash) {
    window.history.replaceState(window.history.state, '', window.location.pathname)
  }
}

export const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
