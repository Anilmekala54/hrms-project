import { useCallback, useEffect, useMemo, useState } from 'react'
import { setUnauthorizedHandler, tokenStorage } from '../services/api'
import * as authService from '../services/authService'
import { AuthContext } from './useAuth'

/**
 * The service worker only caches the app's own files ("workbox-precache-..."),
 * never API data. As a safety net, sign-out removes any other cache in case one
 * ever appears (e.g. from a future change), so no data outlives the session.
 */
function clearDataCaches() {
  if (!('caches' in window)) return
  caches.keys()
    .then((names) => Promise.all(names.filter((n) => !n.startsWith('workbox-precache')).map((n) => caches.delete(n))))
    .catch(() => {})
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  // true while we check a saved token on first load
  const [initializing, setInitializing] = useState(() => Boolean(tokenStorage.get()))

  const logout = useCallback(() => {
    tokenStorage.clear()
    setUser(null)
    clearDataCaches()
  }, [])

  // Any 401 from the API (expired token, deactivated account) signs the user out.
  useEffect(() => {
    setUnauthorizedHandler(logout)
    return () => setUnauthorizedHandler(null)
  }, [logout])

  // On page load/refresh: if a token is saved, ask the API who we are.
  useEffect(() => {
    if (!tokenStorage.get()) return
    authService
      .getCurrentUser()
      .then(setUser)
      .catch(() => logout())
      .finally(() => setInitializing(false))
  }, [logout])

  const login = useCallback(async (email, password) => {
    const data = await authService.login(email, password)
    tokenStorage.set(data.access_token)
    setUser(data.user)
    return data.user
  }, [])

  const refreshUser = useCallback(async () => {
    const fresh = await authService.getCurrentUser()
    setUser(fresh)
    return fresh
  }, [])

  // The API returns a new token because a password change signs out old ones.
  const changePassword = useCallback(async (currentPassword, newPassword) => {
    const data = await authService.changePassword(currentPassword, newPassword)
    tokenStorage.set(data.access_token)
    setUser(data.user)
    return data.user
  }, [])

  const value = useMemo(
    () => ({ user, initializing, login, logout, refreshUser, changePassword }),
    [user, initializing, login, logout, refreshUser, changePassword],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
