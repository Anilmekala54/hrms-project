import { useEffect, useState } from 'react'
import { NavLink, useLocation } from 'react-router'
import { getPendingLeaveCount } from '../../services/leaveService'
import { LEAVE_CHANGED } from '../../utils/leave'
import { useAuth } from '../../context/AuthContext'
import { isStaff } from '../../utils/constants'
import Logo from '../common/Logo'
import { EMPLOYEE_NAV, STAFF_NAV } from './navConfig'

export default function Sidebar({ onNavigate }) {
  const { user } = useAuth()
  const staff = isStaff(user)
  const groups = staff ? STAFF_NAV : EMPLOYEE_NAV
  const badges = { pendingLeave: usePendingLeaveCount(staff) }

  return (
    <div className="flex h-full flex-col">
      <div className="flex h-14 shrink-0 items-center px-4">
        <Logo />
      </div>

      <nav className="flex-1 overflow-y-auto px-3 pb-6" aria-label="Main">
        {groups.map((group, index) => (
          <div key={group.heading ?? index} className={group.heading ? 'mt-5' : 'mt-2'}>
            {group.heading && (
              <p className="mb-1.5 px-3 text-xs font-medium uppercase tracking-wide text-muted">{group.heading}</p>
            )}
            <ul className="space-y-0.5">
              {group.items.map((item) => (
                <li key={item.to}>
                  <NavItem item={item} onNavigate={onNavigate} badge={item.badge ? badges[item.badge] : 0} />
                </li>
              ))}
            </ul>
          </div>
        ))}
      </nav>
    </div>
  )
}

function NavItem({ item, onNavigate, badge }) {
  const Icon = item.icon
  return (
    <NavLink
      to={item.to}
      end={item.end}
      onClick={onNavigate}
      className={({ isActive }) =>
        [
          'flex h-9 items-center gap-2.5 rounded-control px-3 text-sm transition-colors',
          isActive ? 'bg-primary-tint font-medium text-primary' : 'text-ink-secondary hover:bg-page hover:text-ink',
        ].join(' ')
      }
    >
      <Icon size={17} strokeWidth={1.75} aria-hidden="true" />
      <span className="flex-1 truncate">{item.label}</span>
      {item.soon && <span className="text-[11px] text-muted">Soon</span>}
      {badge > 0 && (
        <span className="tabular min-w-5 rounded-full bg-primary px-1.5 text-center text-[11px] font-semibold leading-5 text-white"
          aria-label={`${badge} waiting`}>
          {badge}
        </span>
      )}
    </NavLink>
  )
}

/** Pending leave requests for the badge; refreshed on navigation and after decisions. */
function usePendingLeaveCount(enabled) {
  const [count, setCount] = useState(0)
  const { pathname } = useLocation()
  useEffect(() => {
    if (!enabled) return
    let current = true
    const load = () => getPendingLeaveCount().then((n) => current && setCount(n)).catch(() => {})
    load()
    window.addEventListener(LEAVE_CHANGED, load)
    return () => {
      current = false
      window.removeEventListener(LEAVE_CHANGED, load)
    }
  }, [enabled, pathname])
  return enabled ? count : 0
}
