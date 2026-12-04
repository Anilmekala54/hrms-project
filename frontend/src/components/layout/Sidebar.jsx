import { NavLink } from 'react-router'
import { useAuth } from '../../context/AuthContext'
import { isStaff } from '../../utils/constants'
import Logo from '../common/Logo'
import { EMPLOYEE_NAV, STAFF_NAV } from './navConfig'

export default function Sidebar({ onNavigate }) {
  const { user } = useAuth()
  const groups = isStaff(user) ? STAFF_NAV : EMPLOYEE_NAV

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
                  <NavItem item={item} onNavigate={onNavigate} />
                </li>
              ))}
            </ul>
          </div>
        ))}
      </nav>
    </div>
  )
}

function NavItem({ item, onNavigate }) {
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
    </NavLink>
  )
}
