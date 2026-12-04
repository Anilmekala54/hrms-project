import {
  BarChart3,
  Building2,
  CalendarDays,
  Clock,
  House,
  ListChecks,
  Settings,
  Star,
  Sun,
  User,
  Users,
} from 'lucide-react'

/*
  Sidebar menus per role, following the design.
  `soon: true` items are modules planned for later versions; they open a
  "coming soon" page instead of showing made-up data.
*/
export const STAFF_NAV = [
  { items: [{ to: '/admin', label: 'Overview', icon: House }] },
  {
    heading: 'Workforce',
    items: [
      { to: '/employees', label: 'Employees', icon: Users },
      { to: '/departments', label: 'Departments', icon: Building2 },
      { to: '/designations', label: 'Designations', icon: Star, soon: true },
    ],
  },
  {
    heading: 'Time',
    items: [
      { to: '/attendance', label: 'Attendance', icon: Clock, soon: true },
      { to: '/leave', label: 'Leave Management', icon: CalendarDays, soon: true },
      { to: '/holidays', label: 'Holidays', icon: Sun, soon: true },
    ],
  },
  {
    heading: 'Insights',
    items: [
      { to: '/reports', label: 'Reports', icon: BarChart3, soon: true },
      { to: '/settings', label: 'Settings', icon: Settings, soon: true },
    ],
  },
]

export const EMPLOYEE_NAV = [
  {
    items: [
      { to: '/me', label: 'My Dashboard', icon: House, end: true },
      { to: '/me/attendance', label: 'My Attendance', icon: Clock, soon: true },
      { to: '/me/leave/apply', label: 'Apply for Leave', icon: CalendarDays, soon: true },
      { to: '/me/leave/history', label: 'Leave History', icon: ListChecks, soon: true },
      { to: '/me/profile', label: 'My Profile', icon: User },
    ],
  },
]

/** Every "coming soon" route, so App.jsx can register them in one place. */
export const SOON_ROUTES = [...STAFF_NAV, ...EMPLOYEE_NAV]
  .flatMap((group) => group.items)
  .filter((item) => item.soon)
