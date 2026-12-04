import { useAuth } from '../context/AuthContext'
import { homePathFor } from '../routes/ProtectedRoute'
import Button from '../components/common/Button'

export default function NotFound() {
  const { user } = useAuth()
  return (
    <div className="flex min-h-svh flex-col items-center justify-center px-4 text-center">
      <p className="tabular text-[28px] font-semibold text-primary">404</p>
      <h1 className="mt-2 text-[22px] font-semibold">Page not found</h1>
      <p className="mt-1 text-ink-secondary">The page you are looking for does not exist or was moved.</p>
      <Button className="mt-6" to={user ? homePathFor(user) : '/login'}>
        {user ? 'Go to dashboard' : 'Go to sign in'}
      </Button>
    </div>
  )
}
