import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from '../context/AuthContext'
import { isStaff } from '../utils/constants'
import FullPageSpinner from '../components/common/FullPageSpinner'

/**
 * Wrap routes that need a signed-in user.
 *   <ProtectedRoute />                      any signed-in user
 *   <ProtectedRoute roles={['admin','hr']}/> only those roles
 *
 * This only controls what the browser shows. The real protection is on the
 * backend, which checks the token and role on every API call.
 */
export default function ProtectedRoute({ roles }) {
  const { user, initializing } = useAuth()
  const location = useLocation()

  if (initializing) return <FullPageSpinner />

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  // Still on a temporary password: nothing else until they choose their own.
  // (The API enforces the same rule.)
  if (user.must_change_password) {
    return <Navigate to="/change-password" replace />
  }

  if (roles && !roles.includes(user.role)) {
    return <Navigate to={homePathFor(user)} replace />
  }

  return <Outlet />
}

// eslint-disable-next-line react-refresh/only-export-components
export function homePathFor(user) {
  return isStaff(user) ? '/admin' : '/me'
}
