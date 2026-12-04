import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { setUnauthorizedHandler, tokenStorage } from '../services/api'
import * as authService from '../services/authService'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  // true while we check a saved token on first load
  const [initializing, setInitializing] = useState(() => Boolean(tokenStorage.get()))

  const logout = useCallback(() => {
    tokenStorage.clear()
    setUser(null)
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

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside <AuthProvider>')
  return context
}
