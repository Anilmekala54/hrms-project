import { createContext, useContext } from 'react'

/** Holds { user, initializing, login, logout, refreshUser, changePassword }; provided by <AuthProvider>. */
export const AuthContext = createContext(null)

/** The signed-in user and the sign-in actions. Use inside <AuthProvider>. */
export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside <AuthProvider>')
  return context
}
