import { Download, KeyRound, LogOut, Mail, ShieldCheck, User } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { useAuth } from '../../context/useAuth'
import { ROLE_LABELS, ROLES } from '../../utils/constants'
import { requestInstall, useInstallState } from '../../pwa/installPrompt'
import Avatar from '../common/Avatar'

const itemClass = 'flex w-full items-center gap-2 px-4 py-2.5 text-left text-sm text-ink hover:bg-page'

/** Menu links. Admins manage their own sign-in details on Account security;
 *  HR and employees keep the existing Change password page. */
function menuLinks(user) {
  const profile = user?.employee ? [{ to: '/me/profile', label: 'My profile', icon: User }] : []
  if (user?.role !== ROLES.ADMIN) {
    return [...profile, { to: '/change-password', label: 'Change password', icon: KeyRound }]
  }
  return [
    ...profile,
    { to: '/account/security', label: 'Account security', icon: ShieldCheck },
    { to: '/account/security?tab=email', label: 'Change email', icon: Mail },
    { to: '/account/security?tab=password', label: 'Change password', icon: KeyRound },
  ]
}

function displayName(user) {
  const employee = user?.employee
  return employee ? `${employee.first_name} ${employee.last_name}` : user?.email ?? ''
}

export default function UserMenu() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const ref = useRef(null)
  const name = displayName(user)
  const install = useInstallState()

  // Close when clicking elsewhere or pressing Escape
  useEffect(() => {
    if (!open) return
    const onClick = (e) => !ref.current?.contains(e.target) && setOpen(false)
    const onKey = (e) => e.key === 'Escape' && setOpen(false)
    document.addEventListener('mousedown', onClick)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onClick)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  const handleLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="relative" ref={ref}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex items-center rounded-full focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label="Account menu"
      >
        <Avatar name={name} tone="primary" />
      </button>

      {open && (
        <div role="menu" className="absolute right-0 z-30 mt-2 w-64 rounded-panel border border-line bg-surface py-1 shadow-lg">
          <div className="border-b border-line px-4 py-3">
            <p className="truncate font-medium">{name}</p>
            <p className="truncate text-[13px] text-ink-secondary">{user?.email}</p>
            <p className="mt-1 text-xs text-muted">{ROLE_LABELS[user?.role]}</p>
          </div>
          {menuLinks(user).map(({ to, label, icon: Icon }) => (
            <Link key={to} to={to} role="menuitem" onClick={() => setOpen(false)} className={itemClass}>
              <Icon size={16} aria-hidden="true" />
              {label}
            </Link>
          ))}
          {install.available && (
            <button type="button" role="menuitem" className={itemClass}
              onClick={() => { setOpen(false); requestInstall() }}>
              <Download size={16} aria-hidden="true" />
              Install HRMS app
            </button>
          )}
          <button type="button" role="menuitem" onClick={handleLogout} className={`${itemClass} border-t border-line`}>
            <LogOut size={16} aria-hidden="true" />
            Log out
          </button>
        </div>
      )}
    </div>
  )
}
